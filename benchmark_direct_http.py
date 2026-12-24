import time
import judge_http_client as client

if __name__=='__main__':
    for n in (1,10,100,1000):
        start=time.monotonic()
        rows=client.execute_batch('python',[('print(42)','')]*n)
        elapsed=time.monotonic()-start
        passed=sum(r[0]=='finished' and r[1].strip()=='42' for r in rows)
        print(f'{n}: {elapsed:.3f}s, {passed}/{n} correct, {passed/elapsed:.2f} successful cases/s',flush=True)
