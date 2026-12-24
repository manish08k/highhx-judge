"""Native multi-language execution: one locked-down container per submission."""
import json
import os
import subprocess
import tempfile
import uuid

LANGUAGES = ('c', 'cpp', 'java', 'go', 'rust', 'python', 'javascript', 'typescript')


def number(name, default, low, high):
    return max(low, min(high, int(os.getenv(name, str(default)))))


def command(name, slots):
    return ['docker', 'run', '--rm', '-i', '--name', name, '--network', 'none', '--read-only',
            '--tmpfs', '/tmp:rw,exec,nosuid,size=512m,mode=1777',
            '--memory', f'{number("HIGHHX_DOCKER_MEMORY_MB", 1536, 256, 16384)}m',
            '--memory-swap', f'{number("HIGHHX_DOCKER_MEMORY_MB", 1536, 256, 16384)}m',
            '--cpus', str(slots), '--pids-limit', '512', '--cap-drop', 'ALL',
            # Needed by the runner to switch users and clean up; user programs get none of them.
            '--cap-add', 'SETUID', '--cap-add', 'SETGID', '--cap-add', 'KILL',
            '--cap-add', 'CHOWN', '--cap-add', 'FOWNER', '--cap-add', 'DAC_OVERRIDE',
            '--security-opt', 'no-new-privileges', '--log-driver', 'none',
            os.getenv('HIGHHX_SANDBOX_IMAGE', 'highh-sandbox')]


def cpu_share():
    """CPUs this container may really use; can be a fraction on small plans."""
    try:
        with open('/sys/fs/cgroup/cpu.max') as limit:
            quota, period = limit.read().split()
        return int(quota) / int(period)
    except (OSError, ValueError):
        return float(len(os.sched_getaffinity(0)))


def container_memory_mb():
    if not in_container():
        return number('HIGHHX_DOCKER_MEMORY_MB', 1536, 256, 16384)
    try:
        with open('/sys/fs/cgroup/memory.max') as limit:
            return int(limit.read()) // (1024 * 1024)
    except (OSError, ValueError):
        return os.sysconf('SC_PHYS_PAGES') * os.sysconf('SC_PAGE_SIZE') // (1024 * 1024)


def in_container():
    """True inside the judge service image, which is itself the sandbox."""
    return os.getenv('HIGHHX_SANDBOX') == 'container'


def run_source(lang, source, inputs):
    share = cpu_share() if in_container() else 2.0
    # Leave room for the worker itself, then divide what is left.
    memory = max(192, container_memory_mb() - 180)
    fitting = max(1, min(32, int(share), memory // 200))
    slots = number('HIGHHX_CASE_PARALLEL', fitting, 1, 32)
    budget = number('HIGHHX_SUBMISSION_BUDGET', 120, 5, 1800)
    compile_seconds = number('HIGHHX_COMPILE_SECONDS', 60, 5, 300)
    job = dict(language=lang, source=source, inputs=inputs, slots=slots, budget=budget,
               time_limit=number('HIGHHX_CASE_SECONDS', 2, 1, 30),
               wall_factor=max(2.0, min(20.0, slots / max(share, 0.05))),
               memory_mb=number('HIGHHX_CASE_MEMORY_MB', min(256, max(64, memory // slots)), 64, 2048),
               compile_seconds=compile_seconds,
               compile_mb=number('HIGHHX_COMPILE_MEMORY_MB', min(1024, memory), 128, 8192),
               output_total=number('HIGHHX_OUTPUT_TOTAL_MB', 2, 1, 64) * 1024 * 1024)
    name = 'highh-' + uuid.uuid4().hex
    if in_container():
        # A clean environment keeps the queue password away from the judging process.
        run = ['python3', '-I', os.getenv('HIGHHX_RUNNER', '/opt/runner.py')]
        env = {'PATH': os.environ.get('PATH', os.defpath), 'HIGHHX_JAIL': os.getenv('HIGHHX_JAIL', '/opt/jail')}
    else:
        run, env = command(name, slots), None
    with tempfile.TemporaryFile() as output:
        try:
            subprocess.run(run, input=json.dumps(job).encode(), stdout=output,
                           stderr=subprocess.DEVNULL, timeout=budget + compile_seconds + 60, env=env)
        except subprocess.TimeoutExpired:
            if not in_container():
                subprocess.run(['docker', 'kill', name], capture_output=True, timeout=30)
        except OSError:
            pass
        output.seek(0)
        rows = [None] * len(inputs)
        for line in output:
            try:
                message = json.loads(line)
            except ValueError:
                break
            if 'compile_error' in message:
                return [('compilation_error', message['compile_error'], None, 0)] * len(inputs)
            rows[message['index']] = tuple(message['row'])
    return [row or ('error', 'Sandbox did not run this case', None, 0) for row in rows]


def execute_batch(lang, items, progress=None):
    """items is a list of (source, stdin). Each distinct source is compiled only once."""
    if lang not in LANGUAGES:
        return [('error', 'Unsupported language', None, 0)] * len(items)
    groups = {}
    for index, (source, _) in enumerate(items):
        groups.setdefault(source, []).append(index)
    rows = [None] * len(items)
    for source, indexes in groups.items():
        for index, row in zip(indexes, run_source(lang, source, [items[i][1] for i in indexes])):
            rows[index] = row
        if progress:
            progress([row for row in rows if row is not None])
    return rows
