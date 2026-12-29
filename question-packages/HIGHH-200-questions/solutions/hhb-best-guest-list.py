"""Reference solution: Company Retreat Guest List
Time: O(n)   Space: O(n)
"""
def _solve(n,edges,fun):
    g=[[] for _ in range(n)]
    for u,v in edges:g[u].append(v);g[v].append(u)
    par=[-1]*n;order=[0]
    for u in order:
        for v in g[u]:
            if v!=par[u]:par[v]=u;order.append(v)
    a=fun[:];b=[0]*n
    for u in reversed(order[1:]):
        p=par[u];a[p]+=b[u];b[p]+=max(a[u],b[u])
    return max(a[0],b[0],0)


class Solution:
    def bestGuestList(self, n, edges, fun):
        return _solve(n, edges, fun)
