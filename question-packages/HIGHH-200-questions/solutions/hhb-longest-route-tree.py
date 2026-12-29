"""Reference solution: Longest Route In The Park
Time: O(n)   Space: O(n)
"""
def _solve(n,edges):
    g=[[] for _ in range(n)]
    for u,v,w in edges:g[u].append((v,w));g[v].append((u,w))
    def far(s):
        d=[-1]*n;d[s]=0;st=[s]
        while st:
            u=st.pop()
            for v,w in g[u]:
                if d[v]<0:d[v]=d[u]+w;st.append(v)
        m=max(range(n),key=d.__getitem__);return m,d[m]
    return far(far(0)[0])[1]


class Solution:
    def longestRouteTree(self, n, edges):
        return _solve(n, edges)
