"""Runs inside the container as root: compile once, run every case as an unprivileged user.

Expected outputs never enter the sandbox, so user code cannot read them or forge a verdict.
"""
import json, os, queue, shutil, signal, subprocess, sys, tempfile, threading, time

BUILD = '/tmp/build'
CAP = 65536
COMPILER_UID = 19999
DISK = 256 * 1024 * 1024
FIRST_UID = 20000

# language: (file, compile command, run command, time multiplier, limit address space)
SPECS = {
    'c':          ('main.c',    ['gcc', '-O2', '-std=gnu17', 'main.c', '-o', 'main', '-lm'], [BUILD + '/main'], 1, True),
    'cpp':        ('main.cpp',  ['g++', '-O2', '-std=gnu++17', 'main.cpp', '-o', 'main'], [BUILD + '/main'], 1, True),
    'rust':       ('main.rs',   ['rustc', '-O', 'main.rs', '-o', 'main'], [BUILD + '/main'], 1, True),
    'go':         ('main.go',   ['go', 'build', '-o', 'main', 'main.go'], [BUILD + '/main'], 1, False),
    'java':       ('Main.java', ['javac', '-J-Xmx512m', 'Main.java'],
                   ['java', '-Xmx256m', '-Xss64m', '-XX:+UseSerialGC', '-XX:TieredStopAtLevel=1', '-cp', BUILD, 'Main'], 2, False),
    'python':     ('main.py',   ['python3', '-m', 'py_compile', 'main.py'], ['python3', BUILD + '/main.py'], 2, True),
    'javascript': ('main.js',   ['node', '--check', 'main.js'], ['node', '--stack-size=65500', BUILD + '/main.js'], 2, False),
    'typescript': ('main.ts',   None, ['node', '--experimental-strip-types', '--no-warnings', BUILD + '/main.ts'], 2, False),
}

ENV = {'PATH': os.environ.get('PATH', os.defpath), 'HOME': '/tmp', 'LANG': 'C.UTF-8'}


JAIL = os.environ.get('HIGHHX_JAIL', '/opt/jail')


def kill_user(uid):
    """Kill everything the user left behind, including processes that called setsid."""
    for _ in range(5):
        found = False
        for name in os.listdir('/proc'):
            if not name.isdigit():
                continue
            try:
                if os.stat('/proc/' + name).st_uid == uid:
                    os.kill(int(name), signal.SIGKILL)
                    found = True
            except OSError:
                pass
        if not found:
            return


def clean_files(uid):
    for root in ('/tmp', '/dev/shm'):
        for entry in os.scandir(root):
            try:
                if entry.stat(follow_symlinks=False).st_uid != uid:
                    continue
                if entry.is_dir(follow_symlinks=False):
                    shutil.rmtree(entry.path, ignore_errors=True)
                else:
                    os.unlink(entry.path)
            except OSError:
                pass


def usage_of(uid):
    """Resident memory of everything the user is running."""
    total = 0
    for name in os.listdir('/proc'):
        if not name.isdigit():
            continue
        try:
            if os.stat('/proc/' + name).st_uid != uid:
                continue
            with open(f'/proc/{name}/status') as status:
                for line in status:
                    if line.startswith('VmRSS:'):
                        total += int(line.split()[1]) * 1024
                        break
        except (OSError, ValueError):
            pass
    return total


def spawn(cmd, uid, limits, stdin, stdout, stderr, cwd, timeout, env, memory_mb):
    """Returns (return code, timed out, limit hit, peak bytes, elapsed ms, CPU seconds)."""
    start = time.monotonic()
    # No fallback: if the jail cannot start, nothing runs.
    process = subprocess.Popen([JAIL, 'prlimit', *limits, '--', *cmd], stdin=stdin, stdout=stdout, stderr=stderr,
                               cwd=cwd, env=env, user=uid, group=uid, extra_groups=[], start_new_session=True)
    expired, done = threading.Event(), threading.Event()
    exceeded = []
    free_before = shutil.disk_usage('/tmp').free

    def watch():
        deadline = start + timeout
        while not done.wait(0.02):
            if time.monotonic() > deadline:
                expired.set()
            elif usage_of(uid) > memory_mb * 1024 * 1024:
                exceeded.append('Memory limit exceeded')
            elif free_before - shutil.disk_usage('/tmp').free > DISK:
                exceeded.append('Disk limit exceeded')
            else:
                continue
            kill_user(uid)

    watcher = threading.Thread(target=watch)
    watcher.start()
    _, status, usage = os.wait4(process.pid, 0)
    done.set()
    watcher.join()
    elapsed = round((time.monotonic() - start) * 1000)
    process.returncode = os.waitstatus_to_exitcode(status)
    kill_user(uid)
    return (process.returncode, expired.is_set(), exceeded[0] if exceeded else None,
            usage.ru_maxrss * 1024, elapsed, usage.ru_utime + usage.ru_stime)


def text(stream):
    stream.seek(0)
    return stream.read(CAP).decode('utf-8', 'replace')


def compile_source(lang, source, seconds, memory_mb, threads):
    filename, command, *_, limit_memory = SPECS[lang]
    if lang == 'java':
        command = ['javac', f'-J-Xmx{max(64, memory_mb // 2)}m', f'-J-XX:ActiveProcessorCount={threads}', filename]
    elif lang == 'go':
        command = [*command[:2], '-p', str(threads), *command[2:]]
    os.mkdir(BUILD, 0o755)
    with open(os.path.join(BUILD, filename), 'w', encoding='utf-8') as out:
        out.write(source)
    os.chown(BUILD, COMPILER_UID, COMPILER_UID)
    error = None
    if command:
        env = dict(ENV, GOCACHE='/tmp/gocache', GOPATH='/tmp/go', CGO_ENABLED='0', GOMAXPROCS=str(threads),
                   GOMEMLIMIT=f'{memory_mb * 3 // 4}MiB')
        limits = [f'--cpu={seconds}', '--fsize=268435456', '--core=0', '--nofile=256', '--nproc=512']
        if limit_memory:
            limits.append(f'--as={max(memory_mb, 512) * 1024 * 1024}')
        with tempfile.TemporaryFile() as log:
            code, expired, hit, *_ = spawn(command, COMPILER_UID, limits, subprocess.DEVNULL, log, log,
                                           BUILD, seconds, env, memory_mb)
            if hit:
                error = 'Compilation: ' + hit.lower()
            elif expired or code == -signal.SIGXCPU:
                error = 'Compilation timed out'
            elif code:
                error = text(log) or 'Compilation failed'
        clean_files_except_build()
    # The build directory becomes read-only for the programs under test.
    for root, dirs, files in os.walk(BUILD):
        for name in [''] + dirs + files:
            path = os.path.join(root, name)
            os.lchown(path, 0, 0)
            if not os.path.islink(path):
                os.chmod(path, os.stat(path).st_mode & 0o755 | 0o444)
    return error


def clean_files_except_build():
    for entry in os.scandir('/tmp'):
        if entry.path != BUILD and entry.stat(follow_symlinks=False).st_uid == COMPILER_UID:
            if entry.is_dir(follow_symlinks=False):
                shutil.rmtree(entry.path, ignore_errors=True)
            else:
                os.unlink(entry.path)


def run_command(lang, memory_mb):
    command = SPECS[lang][2]
    heap = max(32, memory_mb * 3 // 4)
    if lang == 'java':
        return ['java', f'-Xmx{heap}m', f'-Xss{min(64, heap // 4)}m', '-XX:ActiveProcessorCount=1', *command[3:]]
    if lang in ('javascript', 'typescript'):
        return ['node', f'--max-old-space-size={heap}', *command[1:]]
    return command


def run_case(lang, stdin, uid, limit, memory_mb, private, wall_factor):
    limit_memory = SPECS[lang][4]
    limits = [f'--cpu={int(limit) + 1}', f'--fsize={CAP}', '--core=0', '--nofile=64', '--nproc=256']
    if limit_memory:
        limits.append(f'--as={memory_mb * 1024 * 1024}')
    work = tempfile.mkdtemp(prefix='case-')
    os.chown(work, uid, uid)
    try:
        with tempfile.TemporaryFile(dir=private) as given, tempfile.TemporaryFile(dir=private) as out, \
                tempfile.TemporaryFile(dir=private) as err:
            given.write(stdin.encode())
            given.seek(0)
            env = dict(ENV, GOMAXPROCS='1', GOMEMLIMIT=f'{memory_mb * 3 // 4}MiB')
            # Wall time is stretched on fractional CPUs; the verdict uses CPU time.
            code, expired, hit, memory, elapsed, cpu = spawn(
                run_command(lang, memory_mb), uid, limits, given, out, err, work, limit * wall_factor, env,
                memory_mb)
            if hit:
                return ['runtime_error', hit, memory, elapsed]
            if expired or code == -signal.SIGXCPU or cpu > limit:
                return ['time_limit_exceeded', '', memory, elapsed]
            if code:
                message = text(err) or (f'Killed by signal {-code}' if code < 0 else f'Exit code {code}')
                return ['runtime_error', message, memory, elapsed]
            return ['finished', text(out), memory, elapsed]
    finally:
        clean_files(uid)


def reset(slots):
    """The judge service is long lived: nothing may survive from one submission to the next."""
    for uid in [COMPILER_UID, *range(FIRST_UID, FIRST_UID + slots)]:
        kill_user(uid)
        clean_files(uid)
    for entry in os.scandir('/tmp'):
        if entry.name in ('build', 'gocache', 'go') or entry.name.startswith(('private-', 'case-')):
            shutil.rmtree(entry.path, ignore_errors=True)


def main():
    job = json.load(sys.stdin)
    if not os.access(JAIL, os.X_OK):
        sys.exit('Refusing to run code: jail is missing')  # fail closed
    reset(job['slots'])
    try:
        judge(job)
    finally:
        reset(job['slots'])


def judge(job):
    lang, inputs = job['language'], job['inputs']
    error = compile_source(lang, job['source'], job['compile_seconds'], job['compile_mb'], job['slots'])
    if error:
        print(json.dumps({'compile_error': error[:CAP]}), flush=True)
        return
    limit = job['time_limit'] * SPECS[lang][3]
    deadline = time.monotonic() + job['budget']
    private = tempfile.mkdtemp(prefix='private-')  # mode 0700, root only
    pending = queue.Queue()
    for index in range(len(inputs)):
        pending.put(index)
    lock = threading.Lock()
    # Results cross the queue and are stored, so the total output is bounded too.
    remaining = [job.get('output_total', 8 * 1024 * 1024)]

    def work(slot):
        while True:
            try:
                index = pending.get_nowait()
            except queue.Empty:
                return
            left = deadline - time.monotonic()
            if left <= 0:
                row = ['time_limit_exceeded', 'Total time budget exhausted', None, 0]
            else:
                try:
                    row = run_case(lang, inputs[index], FIRST_UID + slot, min(limit, max(left, 0.1)),
                                   job['memory_mb'], private, job['wall_factor'])
                except Exception as exc:
                    row = ['error', f'Sandbox failure: {type(exc).__name__}', None, 0]
            with lock:
                remaining[0] -= len(row[1].encode())
                if remaining[0] < 0:
                    row = ['runtime_error', 'Total output limit exceeded', row[2], row[3]]
                print(json.dumps({'index': index, 'row': row}), flush=True)

    threads = [threading.Thread(target=work, args=(slot,)) for slot in range(job['slots'])]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()


if __name__ == '__main__':
    main()
