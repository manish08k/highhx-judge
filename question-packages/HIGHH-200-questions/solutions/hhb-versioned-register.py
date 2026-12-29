"""Reference solution: Read A Register As Of A Time
Time: O((w + q) log w)   Space: O(w)
"""
def _solve(writes,queries):
    import bisect
    times={};vals={}
    for t,(k,v) in enumerate(writes,1):times.setdefault(k,[]).append(t);vals.setdefault(k,[]).append(v)
    out=[]
    for k,t in queries:
        i=bisect.bisect_right(times.get(k,[]),t)
        out.append(vals[k][i-1] if i else 0)
    return out


class Solution:
    def versionedRegister(self, writes, queries):
        return _solve(writes, queries)
