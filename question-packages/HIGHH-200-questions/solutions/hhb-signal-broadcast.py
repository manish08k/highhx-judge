"""Reference solution: Time For The Alert To Spread
Time: O((n + m) log n)   Space: O(n + m)
"""
def _solve(n,edges,source):
    import heapq
    g=[[] for _ in range(n)]
    for u,v,w in edges:g[u].append((v,w));g[v].append((u,w))
    d={};h=[(0,source)]
    while h:
        t,u=heapq.heappop(h)
        if u in d:continue
        d[u]=t
        for v,w in g[u]:
            if v not in d:heapq.heappush(h,(t+w,v))
    return max(d.values()) if len(d)==n else -1


class Solution:
    def signalBroadcast(self, n, edges, source):
        return _solve(n, edges, source)
