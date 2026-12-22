import os,sys,resource,subprocess,json
# Separate process per invocation: child resource counters do not mix concurrent jobs.
path=sys.argv[1]
try:
 r=subprocess.run(sys.argv[2:]); code=r.returncode
finally:
 m=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
 with open(path,'w') as f: json.dump({'memory_bytes':m if sys.platform=='darwin' else m*1024},f)
sys.exit(code if code>=0 else 128-code)
