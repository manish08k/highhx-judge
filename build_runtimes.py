"""Build step: precompile the WASM runtimes and the Python standard library."""
import pathlib, sys
import wasmtime
import wasm_worker

ROOT = pathlib.Path(__file__).resolve().parent / 'runtimes'

def main():
    for path in (ROOT / 'python' / 'python.wasm', ROOT / 'javascript' / 'qjs.wasm'):
        engine = wasm_worker.make_engine()
        path.with_suffix('.cwasm').write_bytes(wasmtime.Module.from_file(engine, str(path)).serialize())
        print('Precompiled', path.name, flush=True)
    # Without cached bytecode every run recompiles its imports (about 3x slower).
    engine = wasm_worker.make_engine()
    linker = wasmtime.Linker(engine)
    linker.define_wasi()
    store = wasmtime.Store(engine)
    store.set_fuel(10 ** 12)
    wasi = wasmtime.WasiConfig()
    wasi.argv = ['python', '-c', 'import compileall,py_compile,sys;sys.exit(not compileall.compile_dir("/sandbox/lib",quiet=2,invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH))']
    wasi.env = [('PYTHONHOME', '/sandbox')]
    wasi.preopen_dir(str(ROOT / 'python' / 'lib'), '/sandbox/lib', fs_mutable=True)
    wasi.inherit_stderr()
    store.set_wasi(wasi)
    module = wasmtime.Module.deserialize_file(engine, str(ROOT / 'python' / 'python.cwasm'))
    try:
        linker.instantiate(store, module).exports(store)['_start'](store)
    except wasmtime.ExitTrap as exit:
        if exit.code: print('Some library files did not compile', file=sys.stderr)
    print('Python library bytecode ready', flush=True)

if __name__ == '__main__':
    main()
