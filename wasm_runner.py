"""Opt-in experimental Python WASI adapter; never runs native user code."""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading

ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / 'runtimes' / 'python'
LOCK = threading.BoundedSemaphore(1)


def available():
    return (os.getenv('HIGHHX_WASM_ENABLED') == '1' and
            importlib.util.find_spec('wasmtime') is not None and
            (RUNTIME / 'python.wasm').is_file() and (RUNTIME / 'lib').is_dir())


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


def execute_batch(cases, progress=None):
    rows = []
    # Bound each worker invocation independently; never classify unrun cases as TLE.
    for offset in range(0, len(cases), 8):
        rows.extend(_execute_chunk(cases[offset:offset+8]))
        if progress: progress(rows)
        if any(row[0] == "error" for row in rows):
            break
    return rows + [("error", "Case not executed", None, 0)] * (len(cases)-len(rows))

def _execute_chunk(cases):
    """One isolated worker per submission; a fresh WASI store per case."""
    import json
    if not available():
        return [('error', 'Python WASM unavailable', None, 0)] * len(cases)
    if any(len(code.encode()) > 65536 or len(stdin.encode()) > 65536 for code, stdin in cases):
        return [('error', 'Input limit exceeded', None, 0)] * len(cases)
    with LOCK, tempfile.TemporaryDirectory(prefix='highhx-batch-') as directory:
        cmd = [sys.executable, '-I', str(ROOT / 'wasm_worker.py'), '--batch', str(RUNTIME / 'python.wasm')]
        try:
            result = subprocess.run(cmd, input=json.dumps(cases).encode(), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd=directory, env={'PATH':os.defpath,'HOME':str(Path.home())}, timeout=int(os.getenv('HIGHHX_BATCH_TIMEOUT','60')))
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
