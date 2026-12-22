"""Isolated worker: only a disposable runtime directory is exposed to WASI."""
import sys
from pathlib import Path
import wasmtime


def main():
    root = Path(sys.argv[1]).resolve()
    config = wasmtime.Config()
    config.consume_fuel = True
    config.parallel_compilation = False
    if sys.platform == 'linux':
        config.target = 'x86_64-unknown-linux-gnu'
    config.cache = True
    engine = wasmtime.Engine(config)
    store = wasmtime.Store(engine)
    store.set_fuel(5_000_000_000)
    store.set_limits(memory_size=128 * 1024 * 1024)
    wasi = wasmtime.WasiConfig()
    wasi.argv = ['python', '-B', '/sandbox/program.py']
    wasi.env = [('PYTHONHOME', '/sandbox')]
    # The directory is a private disposable copy, never the shared runtime.
    wasi.preopen_dir(
        str(root / 'guest'), '/sandbox', fs_mutable=False
    )
    wasi.preopen_dir(
        str(Path(sys.argv[2]).resolve().parent / 'lib'),
        '/sandbox/lib',
        fs_mutable=False
    )
    wasi.stdin_file = str(root / 'stdin')
    wasi.stdout_file = str(root / 'stdout')
    wasi.stderr_file = str(root / 'stderr')
    store.set_wasi(wasi)
    linker = wasmtime.Linker(engine)
    linker.define_wasi()
    compiled = Path(sys.argv[2]).with_suffix('.cwasm')
    module = (wasmtime.Module.deserialize_file(engine, str(compiled))
              if compiled.is_file() else
              wasmtime.Module.from_file(engine, sys.argv[2]))
    try:
        linker.instantiate(store, module).exports(store)['_start'](store)
    except wasmtime.ExitTrap as exc:
        return 0 if exc.code == 0 else 1
    except wasmtime.Trap as exc:
        return 124 if 'fuel' in str(exc).lower() else 1
    return 0

if __name__ == '__main__':
    sys.exit(main())
