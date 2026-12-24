"""Real processes only: a real sandbox, Redis server and Celery worker (no mocks)."""
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CAN_SANDBOX = sys.platform == 'linux' and getattr(os, 'geteuid', lambda: 1)() == 0 and bool(
    shutil.which('gcc') and shutil.which('prlimit'))


def build_sandbox():
    """A world-readable copy of the app plus a compiled jail, like /app in the image."""
    directory = tempfile.TemporaryDirectory(prefix='highh-test-')
    os.chmod(directory.name, 0o755)
    app = Path(directory.name, 'app')
    shutil.copytree(ROOT, app, ignore=shutil.ignore_patterns('*.sqlite3*', '__pycache__', 'frontend', 'runtimes', '.git'))
    for path in [app, *app.rglob('*')]:
        path.chmod(0o755 if path.is_dir() else 0o644)
    jail = str(Path(directory.name, 'jail'))
    subprocess.run(['gcc', '-O2', '-Wall', '-Werror', str(app / 'sandbox' / 'jail.c'), '-o', jail], check=True)
    env = {'HIGHHX_SANDBOX': 'container', 'HIGHHX_JAIL': jail, 'HIGHHX_RUNNER': str(app / 'sandbox' / 'runner.py')}
    return directory, app, env


class Environment:
    def use(self, values):
        previous = {key: os.environ.get(key) for key in values}
        os.environ.update(values)

        def restore():
            for key, value in previous.items():
                os.environ.pop(key, None) if value is None else os.environ.update({key: value})
        self.addCleanup(restore)


@unittest.skipUnless(CAN_SANDBOX, 'needs Linux, root, gcc and prlimit')
class Sandbox(Environment, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory, cls.app, cls.env = build_sandbox()

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    def setUp(self):
        self.use(self.env)

    def run_code(self, code, language='python', stdin=''):
        import docker_runner
        return docker_runner.execute_batch(language, [(code, stdin)])[0]

    def test_batch(self):
        import docker_runner
        rows = docker_runner.execute_batch('python', [('print(int(input())*2)', str(i)) for i in range(20)])
        self.assertEqual([r[1].strip() for r in rows], [str(2 * i) for i in range(20)])

    def test_network_and_namespaces_blocked(self):
        self.assertIn('PermissionError', self.run_code('import socket; socket.socket()')[1])
        code = 'import ctypes; c=ctypes.CDLL(None, use_errno=True); print(c.unshare(0x10000000), c.syscall(435, 0, 0))'
        self.assertEqual(self.run_code(code)[1].split(), ['-1', '-1'])

    def test_missing_jail_fails_closed(self):
        self.use({'HIGHHX_JAIL': '/nonexistent'})
        self.assertEqual(self.run_code('print(1)')[0], 'error')

    def test_secrets_hidden(self):
        self.use({'HIGHHX_REDIS_URL': 'secret'})
        self.assertEqual(self.run_code('import os; print(os.getenv("HIGHHX_REDIS_URL"))')[1].strip(), 'None')

    def test_time_limit(self):
        self.assertEqual(self.run_code('while True: pass')[0], 'time_limit_exceeded')

    def test_memory_limit(self):
        self.use({'HIGHHX_CASE_MEMORY_MB': '64'})
        for language, code in (('python', 'x = bytearray(300*1024*1024)'),
                               ('javascript', 'const a=[]; for(;;) a.push(Buffer.alloc(10*1024*1024, 1))')):
            if shutil.which('node') or language == 'python':
                self.assertEqual(self.run_code(code, language)[0], 'runtime_error', language)

    def test_compiler_limits(self):
        self.use({'HIGHHX_COMPILE_MEMORY_MB': '128', 'HIGHHX_COMPILE_SECONDS': '5'})
        self.assertEqual(self.run_code('#include "/dev/zero"\nint main(){}', 'c')[0], 'compilation_error')

    def test_output_limit(self):
        self.use({'HIGHHX_OUTPUT_TOTAL_MB': '1'})
        import docker_runner
        rows = docker_runner.execute_batch('python', [('print("x"*60000)', '')] * 30)
        self.assertEqual(sum(r[0] == 'finished' for r in rows), 17)

    def test_sql_unprivileged(self):
        done = subprocess.run([sys.executable, '-c', 'import sql_runner; print(sql_runner.execute("select 1", "")[1])'],
                              cwd=self.app, capture_output=True, text=True)
        self.assertEqual(done.stdout.strip(), '[[1]]', done.stderr)


@unittest.skipUnless(CAN_SANDBOX and shutil.which('redis-server'), 'needs the sandbox and redis-server')
class Distributed(Environment, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory, cls.app, sandbox = build_sandbox()
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        cls.redis = subprocess.Popen(['redis-server', '--port', str(port), '--save', '', '--bind', '127.0.0.1'],
                                     stdout=subprocess.DEVNULL, cwd=cls.directory.name)
        cls.env = {'HIGHHX_REDIS_URL': f'redis://127.0.0.1:{port}/0', 'HIGHHX_NATIVE_BACKEND': 'docker',
                   'HIGHHX_FREE_MODE': '1', 'HIGHHX_HEARTBEAT_TTL': '6', 'HIGHHX_WORKER_GRACE': '2'}
        cls.worker_env = {**os.environ, **cls.env, **sandbox, 'HIGHHX_FREE_MODE': '0'}

    @classmethod
    def tearDownClass(cls):
        cls.redis.terminate()
        cls.redis.wait()
        cls.directory.cleanup()

    def setUp(self):
        self.use(self.env)

    def wait(self, check, seconds=90):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if check():
                return
            time.sleep(0.5)
        self.fail('condition not reached')

    def test_health_execution_and_loss_of_worker(self):
        import judge_health
        import remote_runner
        self.wait(lambda: judge_health.status()['workers'] == 0)
        self.assertEqual(remote_runner.available_languages(), [])
        worker = subprocess.Popen([sys.executable, '-m', 'celery', '-A', 'scale_worker:celery', 'worker', '--pool=solo',
                                   '--without-gossip', '--without-mingle', '--without-heartbeat'],
                                  cwd=self.app, env=self.worker_env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            self.wait(lambda: judge_health.status()['workers'] == 1)
            self.assertIn('python', remote_runner.available_languages())
            self.assertEqual(remote_runner.execute('python', 'print(input())', 'hi')[:2], ('finished', 'hi\n'))
        finally:
            worker.kill()  # no chance to deregister: the heartbeat must expire
            worker.wait()
        self.wait(lambda: judge_health.status()['workers'] == 0, 30)
        import scale_queue
        with self.assertRaises(RuntimeError):
            scale_queue.execute_batch('python', [('print(1)', '')], timeout=30)


class Dispatcher(unittest.TestCase):
    def test_holds_work_until_ready_then_retries_failures(self):
        import durable_jobs
        import production
        with tempfile.TemporaryDirectory() as directory:
            db = production.SQLiteRepository(Path(directory, 'q.sqlite3')).connect
            with db() as c:
                durable_jobs.init(c)
                c.execute('create table jobs(id text primary key,data text)')
                c.execute("insert into jobs values ('a','{\"status\":\"queued\"}')")
                durable_jobs.enqueue(c, 'a', 't', 'python', '', [])
            attempts, ready, stop = [], threading.Event(), threading.Event()

            def job(*args, owner=None):
                attempts.append(1)
                if len(attempts) == 1:
                    raise RuntimeError('worker lost')

            def backlog():
                with db() as c:
                    return c.execute('select count(*) from judge_outbox').fetchone()[0]

            with ThreadPoolExecutor(1) as pool:
                thread = threading.Thread(target=durable_jobs.drain, args=(db, job, pool, threading.Semaphore(1)),
                                          kwargs={'ready': ready.is_set, 'stop': stop})
                with self.assertLogs(level='ERROR'):
                    thread.start()
                    time.sleep(1)
                    self.assertEqual(attempts, [])
                    ready.set()
                    deadline = time.monotonic() + 15
                    while backlog() and time.monotonic() < deadline:
                        time.sleep(0.2)
                    stop.set()
                    thread.join()
            self.assertEqual((len(attempts), backlog()), (2, 0))


@unittest.skipUnless(shutil.which('redis-server'), 'needs redis-server')
class Backpressure(unittest.TestCase):
    def test_full_queue_returns_429(self):
        import json
        import urllib.error
        import urllib.request
        with tempfile.TemporaryDirectory() as directory, socket.socket() as a, socket.socket() as b:
            a.bind(('127.0.0.1', 0)); b.bind(('127.0.0.1', 0))
            redis_port, port = a.getsockname()[1], b.getsockname()[1]
            a.close(); b.close()
            app = Path(directory, 'app')
            shutil.copytree(ROOT, app, ignore=shutil.ignore_patterns('*.sqlite3*', '__pycache__', 'runtimes', '.git'))
            redis = subprocess.Popen(['redis-server', '--port', str(redis_port), '--save', ''], cwd=directory,
                                     stdout=subprocess.DEVNULL)
            env = {**os.environ, 'API_PORT': str(port), 'HIGHHX_REDIS_URL': f'redis://127.0.0.1:{redis_port}/0',
                   'HIGHHX_NATIVE_BACKEND': 'docker', 'HIGHHX_FREE_MODE': '1', 'HIGHHX_MAX_BACKLOG': '1'}
            server = subprocess.Popen([sys.executable, 'server.py'], cwd=app, env=env,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            def call(path, data=None, token=''):
                request = urllib.request.Request(f'http://127.0.0.1:{port}{path}',
                    data=json.dumps(data).encode() if data else None, headers={'Authorization': 'Bearer ' + token})
                return json.load(urllib.request.urlopen(request, timeout=10))
            try:
                for _ in range(100):
                    try:
                        health = call('/health')
                        break
                    except OSError:
                        time.sleep(0.1)
                self.assertEqual(health['judge'], {'workers': 0, 'languages': []})
                self.assertFalse(health['execution_enabled'])
                # A worker announces itself but never consumes, so the queue fills up.
                subprocess.run(['redis-cli', '-p', str(redis_port), 'set', 'highh:judge:worker:x', '["python"]'],
                               check=True, stdout=subprocess.DEVNULL)
                time.sleep(3.5)
                token = call('/api/platform/register', {'name': 'queueuser', 'password': 'testpassword'})['token']
                submit = {'problem_id': 'two-sum', 'language': 'python', 'code': 'pass'}
                self.assertIn('id', call('/api/submit', submit, token))
                with self.assertRaises(urllib.error.HTTPError) as full:
                    call('/api/submit', submit, token)
                self.assertEqual(full.exception.code, 429)
            finally:
                server.terminate(); server.wait(); redis.terminate(); redis.wait()


if __name__ == '__main__':
    unittest.main()
