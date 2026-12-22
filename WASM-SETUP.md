# HIGHHX Judge v30 execution update
Existing editors and Judge0 adapter retained. Judge0 is preferred when JUDGE0_URL is configured. Experimental Python WASI fallback requires explicit HIGHHX_WASM_ENABLED=1, the Wasmtime dependency and runtimes/python/{python.wasm,lib}. Do not enable on public Render until security and resource tests pass. No new hosting account is required for local tests. The runtime is not bundled. Other languages require Judge0. No memory measurement is reported for WASI. The disposable directory is writable and per-file size is limited, but aggregate disk usage is not bounded; this is a blocker for public deployment. Render configuration is intentionally unchanged.

Local smoke test after installing requirements-wasm.txt and extracting the runtime:

    HIGHHX_WASM_ENABLED=1 python3 -c 'import remote_runner; print(remote_runner.execute("python", "print(sum([10,20,30]))", ""))'

Expected: ('finished', '60\\n', None). This is not a security test.
