"""Reference solution: Signal Sequences With Banned Pairs
Time: O(k³ log length)   Space: O(k²)
"""
MOD = 1000000007

def _solve(k,banned,length):
    T=[[1]*k for _ in range(k)]
    for a,b in banned:T[a][b]=0
    v=[1]*k;e=length-1
    while e:
        if e&1:v=[sum(T[i][j]*v[j] for j in range(k))%MOD for i in range(k)]
        e>>=1
        if e:
            cols=list(zip(*T))
            T=[[sum(map(int.__mul__,r,c))%MOD for c in cols] for r in T]
    return sum(v)%MOD


class Solution:
    def forbiddenNeighbourSignals(self, k, banned, length):
        return _solve(k, banned, length)
