import os,time
os.environ['HIGHHX_WASM_ENABLED']='1'
import wasm_runner
for n in (1,5,10,100,1000):
    start=time.monotonic()
    rows=wasm_runner.execute_batch([('import sys; print(int(sys.stdin.read())+1)',str(i)) for i in range(n)])
    passed=sum(r[0]=='finished' and r[1].strip()==str(i+1) for i,r in enumerate(rows))
    print(f'{n}: {passed}/{n} correct in {time.monotonic()-start:.3f}s',flush=True)
    if passed!=n: raise SystemExit('Benchmark failed')
