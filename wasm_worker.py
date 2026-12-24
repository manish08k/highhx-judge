"""Isolated worker: only a disposable runtime directory is exposed to WASI."""
import sys
import json, time, tempfile, resource
from pathlib import Path
import wasmtime


def make_engine():
    config = wasmtime.Config()
    config.consume_fuel = True
    config.parallel_compilation = False
    if hasattr(type(config), "memory_init_cow"):
        config.memory_init_cow = False
    return wasmtime.Engine(config)

def load():
    engine = make_engine()
    linker = wasmtime.Linker(engine)
    linker.define_wasi()
    compiled = Path(sys.argv[2]).with_suffix('.cwasm')
    module = None
    if compiled.is_file():
        try:
            module = wasmtime.Module.deserialize_file(engine, str(compiled))
        except wasmtime.WasmtimeError:
            pass
    if module is None:
        module = wasmtime.Module.from_file(engine, sys.argv[2])
        # Cache only host-compatible compiled code, atomically.
        try:
            with tempfile.NamedTemporaryFile(dir=compiled.parent, delete=False) as f:
                temp = Path(f.name)
                try:
                    f.write(module.serialize())
                    f.close()
                    temp.replace(compiled)
                finally:
                    temp.unlink(missing_ok=True)
        except OSError:
            pass
    return engine, linker, module

def run(root, engine, linker, module, language='python'):
    store = wasmtime.Store(engine)
    store.set_fuel(5_000_000_000)
    store.set_limits(memory_size=128 * 1024 * 1024)
    wasi = wasmtime.WasiConfig()
    # The directory is a private disposable copy, never the shared runtime.
    wasi.preopen_dir(str(root / 'guest'), '/sandbox', fs_mutable=False)
    if language == 'javascript':
        wasi.argv = ['qjs', '--std', '/sandbox/program.js']
    else:
        wasi.argv = ['python', '-B', '/sandbox/program.py']
        wasi.env = [('PYTHONHOME', '/sandbox')]
        wasi.preopen_dir(str(Path(sys.argv[2]).resolve().parent / 'lib'), '/sandbox/lib', fs_mutable=False)
    wasi.stdin_file = str(root / 'stdin')
    wasi.stdout_file = str(root / 'stdout')
    wasi.stderr_file = str(root / 'stderr')
    store.set_wasi(wasi)
    # Wasmtime may create large internal backing files during instantiation.
    instance = linker.instantiate(store, module)
    old_limit = resource.getrlimit(resource.RLIMIT_FSIZE)
    cap = min(65536, old_limit[1]) if old_limit[1] != resource.RLIM_INFINITY else 65536
    resource.setrlimit(resource.RLIMIT_FSIZE, (cap, old_limit[1]))
    try:
        instance.exports(store)['_start'](store)
    except wasmtime.ExitTrap as exc:
        return 0 if exc.code == 0 else 1
    except wasmtime.Trap as exc:
        return 124 if 'fuel' in str(exc).lower() else 1
    except (wasmtime.WasmtimeError, OSError):
        return 1
    finally:
        resource.setrlimit(resource.RLIMIT_FSIZE, old_limit)
    return 0

def main():
    engine, linker, module = load()
    if sys.argv[1] not in ('--batch', '--persistent'):
        return run(Path(sys.argv[1]).resolve(), engine, linker, module)
    language = sys.argv[3] if len(sys.argv) > 3 else 'python'
    source = 'program.js' if language == 'javascript' else 'program.py'
    if sys.argv[1] == '--persistent':
        for line in sys.stdin:
            cases = json.loads(line)
            print(json.dumps(run_cases(cases, engine, linker, module, language, source)), flush=True)
    else:
        for row in run_cases(json.load(sys.stdin), engine, linker, module, language, source):
            print(json.dumps(row), flush=True)
    return 0

def run_cases(cases, engine, linker, module, language, source):
    rows = []
    for code, stdin in cases:
        start = time.monotonic()
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as directory:
            root = Path(directory)
            (root / 'guest').mkdir()
            (root / 'guest' / source).write_text(code)
            (root / 'stdin').write_text(stdin)
            rc = run(root, engine, linker, module, language)
            def read(name):
                p = root / name
                return p.read_bytes()[:65536].decode('utf-8','replace') if p.exists() else ''
            status = 'finished' if rc == 0 else 'time_limit_exceeded' if rc == 124 else 'runtime_error'
            rows.append([status, read('stdout' if rc == 0 else 'stderr'), None, round((time.monotonic()-start)*1000)])
    return rows

if __name__ == '__main__':
    sys.exit(main())
