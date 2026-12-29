"""Reference solution: Reachability Under A Weight Ceiling
Time: O((m + q) log(m + q))   Space: O(n + q)
"""
def _solve(n,edges,queries):
    p=list(range(n))
    def find(x):
        while p[x]!=x:p[x]=p[p[x]];x=p[x]
        return x
    es=sorted(edges,key=lambda e:e[2]);i=0;out=[0]*len(queries)
    for k in sorted(range(len(queries)),key=lambda k:queries[k][2]):
        a,b,lim=queries[k]
        while i<len(es) and es[i][2]<lim:p[find(es[i][0])]=find(es[i][1]);i+=1
        out[k]=int(find(a)==find(b))
    return out


class Solution:
    def boundedWeightPaths(self, n, edges, queries):
        return _solve(n, edges, queries)
