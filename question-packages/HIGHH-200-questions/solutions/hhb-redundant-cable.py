"""Reference solution: First Cable That Closes A Loop
Time: O(m α(n))   Space: O(n)
"""
def _solve(n,edges):
    p=list(range(n))
    def find(x):
        while p[x]!=x:p[x]=p[p[x]];x=p[x]
        return x
    for i,(u,v) in enumerate(edges):
        a,b=find(u),find(v)
        if a==b:return i
        p[a]=b
    return -1


class Solution:
    def redundantCable(self, n, edges):
        return _solve(n, edges)
