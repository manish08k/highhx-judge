"""Reference solution: Cheapest Way To Connect Every Village
Time: O(m log m)   Space: O(n)
"""
def _solve(n,edges):
    p=list(range(n))
    def find(x):
        while p[x]!=x:p[x]=p[p[x]];x=p[x]
        return x
    t=used=0
    for u,v,w in sorted(edges,key=lambda e:e[2]):
        a,b=find(u),find(v)
        if a!=b:p[a]=b;t+=w;used+=1
    return t if used==n-1 else -1


class Solution:
    def fiberBudget(self, n, edges):
        return _solve(n, edges)
