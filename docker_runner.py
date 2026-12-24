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


def cpus():
    """CPUs this container may really use (os.cpu_count reports the whole host)."""
    try:
        with open('/sys/fs/cgroup/cpu.max') as limit:
            quota, period = limit.read().split()
        return max(1, int(quota) // int(period))
    except (OSError, ValueError):
        return len(os.sched_getaffinity(0))


def in_container():
    """True inside the judge service image, which is itself the sandbox."""
    return os.getenv('HIGHHX_SANDBOX') == 'container'


def run_source(lang, source, inputs):
    slots = number('HIGHHX_CASE_PARALLEL', min(32, cpus()) if in_container() else 2, 1, 32)
    budget = number('HIGHHX_SUBMISSION_BUDGET', 120, 5, 1800)
    job = dict(language=lang, source=source, inputs=inputs, slots=slots, budget=budget,
               time_limit=number('HIGHHX_CASE_SECONDS', 2, 1, 30),
               memory_mb=number('HIGHHX_CASE_MEMORY_MB', 256, 64, 2048))
    name = 'highh-' + uuid.uuid4().hex
    if in_container():
        # A clean environment keeps the queue password away from the judging process.
        run, env = ['python3', '-I', '/opt/runner.py'], {'PATH': os.environ.get('PATH', os.defpath)}
    else:
        run, env = command(name, slots), None
    with tempfile.TemporaryFile() as output:
        try:
            subprocess.run(run, input=json.dumps(job).encode(), stdout=output,
                           stderr=subprocess.DEVNULL, timeout=budget + 90, env=env)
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
