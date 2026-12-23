"""Opt-in experimental Python WASI adapter; never runs native user code."""
import importlib.util
import free_mode
from runtime_pool import Pool
PERSISTENT = Pool()
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import logging
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED

ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / 'runtimes' / 'python'
WORKERS = max(1, min(4, int(os.getenv("HIGHHX_WASM_WORKERS", "1" if free_mode.enabled() else "2"))))
LOCK = threading.BoundedSemaphore(WORKERS)
POOL = ThreadPoolExecutor(max_workers=WORKERS, thread_name_prefix="wasi")
QJS = ROOT / 'runtimes' / 'javascript' / 'qjs.wasm'
# QuickJS is not Node: provide the one call that function-style problems use.
JS_SHIM = ("globalThis.require=n=>{if(n!=='fs')throw Error('Module not available: '+n);"
           "return{readFileSync:()=>std.in.readAsString()}};")


def available():
    return (os.getenv('HIGHHX_WASM_ENABLED') == '1' and
            importlib.util.find_spec('wasmtime') is not None and
            (RUNTIME / 'python.wasm').is_file() and (RUNTIME / 'lib').is_dir())


def javascript_available():
    return (os.getenv('HIGHHX_WASM_ENABLED') == '1' and
            importlib.util.find_spec('wasmtime') is not None and QJS.is_file())


def execute(code, stdin):
    if not available():
        return 'error', 'Python WASM unavailable', None
    if len(code.encode()) > 65536 or len(stdin.encode()) > 65536:
        return 'error', 'Input limit exceeded', None
    with LOCK, tempfile.TemporaryDirectory(prefix='highhx-wasm-') as directory:
        root = Path(directory)
        guest = root / 'guest'
        guest.mkdir()
        (guest / 'program.py').write_text(code, encoding='utf-8')
        (root / 'stdin').write_text(stdin, encoding='utf-8')
        # Apply OS file-size limit before launching the worker, without preexec_fn.
        launcher = ('import resource,runpy,sys; '
                    'resource.setrlimit(resource.RLIMIT_FSIZE,(65536,65536)); '
                    'sys.argv=sys.argv[1:]; runpy.run_path(sys.argv[0],run_name="__main__")')
        try:
            result = subprocess.run([sys.executable, '-I', '-c', launcher,
                str(ROOT / 'wasm_worker.py'), str(root), str(RUNTIME / 'python.wasm')],
                cwd=root, env={'PATH':os.defpath, 'HOME':str(Path.home())}, stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL, stderr=None, timeout=int(os.getenv('HIGHHX_WASM_TIMEOUT', '15')))
        except subprocess.TimeoutExpired:
            return 'time_limit_exceeded', '', None
        def read(name):
            path = root / name
            if not path.exists(): return ''
            with path.open('rb') as stream: return stream.read(65536).decode('utf-8','replace')
        if result.returncode == 124: return 'time_limit_exceeded', '', None
        if result.returncode == 0: return 'finished', read('stdout'), None
        return 'runtime_error', read('stderr') or f'WASM worker failed: exit code {result.returncode}', None


def batch_size(count):
    # Bound captured output and worker lifetime while amortizing module loading.
    cap = free_mode.limit('HIGHHX_WASM_CHUNK', 24 if free_mode.enabled() else 64, 64)
    return max(1, min(cap, (count + WORKERS - 1) // WORKERS))


def execute_batch(cases, progress=None, language='python'):
    # Shared bounded pool across submissions; preserve original case ordering.
    rows = [None] * len(cases)
    chunk_size = batch_size(len(cases))
    offsets = iter(range(0, len(cases), chunk_size))
    started = time.monotonic()
    pending = {}
    completed = 0
    def schedule():
        offset = next(offsets, None)
        if offset is not None:
            chunk = cases[offset:offset+chunk_size]
            pending[POOL.submit(_execute_chunk, chunk, language)] = (offset, len(chunk))
    for _ in range(WORKERS):
        schedule()
    while pending:
        done, _ = wait(pending, return_when=FIRST_COMPLETED)
        for future in done:
            offset, size = pending.pop(future)
            try:
                result = future.result()
            except Exception:
                result = [("error", "Judge worker failed", None, 0)] * size
            if len(result) != size:
                result = [("error", "Invalid worker response", None, 0)] * size
            rows[offset:offset+size] = result
            completed += size
            if progress:
                progress([row for row in rows if row is not None])
            schedule()
    logging.warning("WASM batch: cases=%d workers=%d chunk=%d wall=%.3fs", len(cases), WORKERS, chunk_size, time.monotonic()-started)
    return rows

def _execute_chunk(cases, language='python'):
    """One isolated worker per submission; a fresh WASI store per case."""
    import json
    javascript = language == 'javascript'
    if not (javascript_available() if javascript else available()):
        return [('error', 'Runtime unavailable', None, 0)] * len(cases)
    if any(len(code.encode()) > 65536 or len(stdin.encode()) > 65536 for code, stdin in cases):
        return [('error', 'Input limit exceeded', None, 0)] * len(cases)
    if javascript:
        cases = [(JS_SHIM + code, stdin) for code, stdin in cases]
    if os.getenv('HIGHHX_PERSISTENT_WASM', '1' if free_mode.enabled() else '0') == '1':
        cmd = [sys.executable, '-I', str(ROOT / 'wasm_worker.py'), '--persistent', str(QJS if javascript else RUNTIME / 'python.wasm'), language]
        try:
            with LOCK:
                return PERSISTENT.execute(cmd, {'PATH':os.defpath,'HOME':str(Path.home())}, cases, max(60, len(cases)*15))
        except Exception:
            return [('error', 'Persistent judge worker interrupted', None, 0)] * len(cases)
    with LOCK, tempfile.TemporaryDirectory(prefix='highhx-batch-') as directory:
        cmd = [sys.executable, '-I', str(ROOT / 'wasm_worker.py'), '--batch', str(QJS if javascript else RUNTIME / 'python.wasm'), language]
        try:
            result = subprocess.run(cmd, input=json.dumps(cases).encode(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=directory, env={'PATH':os.defpath,'HOME':str(Path.home())}, timeout=max(int(os.getenv('HIGHHX_BATCH_TIMEOUT','60')), len(cases)*15))
            output, fallback = result.stdout, 'error'
        except subprocess.TimeoutExpired as exc:
            output, fallback = exc.stdout or b'', 'error'
        rows = []
        for line in output.splitlines():
            try:
                row = json.loads(line)
                if len(row) == 4: rows.append(tuple(row))
            except (ValueError, TypeError): break
        return rows[:len(cases)] + [(fallback, 'Judge infrastructure interrupted; case not executed', None, 0)] * max(0,len(cases)-len(rows))
