import os
import time
import wasm_runner
os.environ['HIGHHX_WASM_ENABLED'] = '1'
for n in (1, 5, 100, 1000):
    start = time.monotonic()
    results = wasm_runner.execute_batch([('print(int(input())+1)', str(i)) for i in range(n)])
    elapsed = time.monotonic() - start
    passed = sum(r[0] == 'finished' and r[1].strip() == str(i+1) for i,r in enumerate(results))
    print(f'{n}: {passed}/{n} correct in {elapsed:.3f}s', flush=True)
    if passed != n: raise SystemExit(1)
