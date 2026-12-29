"""Reference solution: Total Travel From Every Office
Time: O(n)   Space: O(n)
"""
def _solve(n,edges):
    g=[[] for _ in range(n)]
    for u,v in edges:g[u].append(v);g[v].append(u)
    par=[-1]*n;dep=[0]*n;order=[0]
    for u in order:
        for v in g[u]:
            if v!=par[u]:par[v]=u;dep[v]=dep[u]+1;order.append(v)
    size=[1]*n
    for u in reversed(order[1:]):size[par[u]]+=size[u]
    ans=[0]*n;ans[0]=sum(dep)
    for u in order[1:]:ans[u]=ans[par[u]]+n-2*size[u]
    return ans


class Solution:
    def distanceSums(self, n, edges):
        return _solve(n, edges)
