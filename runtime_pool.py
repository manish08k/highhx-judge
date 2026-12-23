"""Bounded reusable host workers; each guest still gets a fresh WASI store."""
import atexit
import json
import queue
import subprocess
import threading
import tempfile
import time

class Worker:
    def __init__(self, cmd, env):
        self.directory = tempfile.TemporaryDirectory(prefix='highh-runtime-')
        self.process = subprocess.Popen(cmd, cwd=self.directory.name, env=env,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.responses = queue.Queue(maxsize=2)
        self.count = 0
        self.reader = threading.Thread(target=self.read, daemon=True)
        self.reader.start()
    def read(self):
        try:
            while True:
                line = self.process.stdout.readline(8 * 1024 * 1024 + 1)
                if not line or len(line) > 8 * 1024 * 1024: break
                self.responses.put_nowait(line)
        except (OSError, ValueError, queue.Full): pass
        finally:
            try: self.responses.put_nowait(None)
            except queue.Full: pass
    def request(self, cases, timeout):
        if self.process.poll() is not None: raise RuntimeError('worker exited')
        # Writing is bounded by the same deadline, including a stalled child.
        def send():
            try:
                self.process.stdin.write(json.dumps(cases).encode() + b'\n')
                self.process.stdin.flush()
            except (OSError, ValueError): pass
        writer = threading.Thread(target=send, daemon=True)
        writer.start()
        line = self.responses.get(timeout=timeout)
        if line is None: raise RuntimeError('worker exited')
        result = json.loads(line)
        if not isinstance(result, list) or len(result) != len(cases) or any(not isinstance(r,list) or len(r)!=4 for r in result):
            raise RuntimeError('invalid response')
        self.count += len(cases)
        return [tuple(r) for r in result]
    def close(self):
        if self.process.poll() is None: self.process.kill()
        self.process.wait()
        self.process.stdin.close()
        self.process.stdout.close()
        self.directory.cleanup()

class Pool:
    def __init__(self):
        self.local = threading.local()
        self.lock = threading.Lock()
        self.workers = set()
        atexit.register(self.close)
    def discard(self, worker):
        with self.lock: self.workers.discard(worker)
        worker.close()
    def execute(self, cmd, env, cases, timeout):
        worker = getattr(self.local, 'worker', None)
        key = tuple(cmd)
        if worker and (self.local.key != key or worker.count + len(cases) > 256 or worker.process.poll() is not None):
            self.discard(worker); worker = None; self.local.worker = None
        if worker is None:
            worker = Worker(cmd, env)
            self.local.worker, self.local.key = worker, key
            with self.lock: self.workers.add(worker)
        try: return worker.request(cases, timeout)
        except Exception:
            self.local.worker = None
            self.discard(worker)
            raise
    def close(self):
        with self.lock: workers = list(self.workers); self.workers.clear()
        for worker in workers: worker.close()
