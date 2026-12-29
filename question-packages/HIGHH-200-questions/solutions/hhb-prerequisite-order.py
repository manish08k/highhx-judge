"""Reference solution: Earliest Lexicographic Course Plan
Time: O((n + m) log n)   Space: O(n + m)
"""
def _solve(n,edges):
    import heapq
    adj=[[] for _ in range(n)];deg=[0]*n
    for u,v in edges:adj[u].append(v);deg[v]+=1
    h=[i for i in range(n) if not deg[i]];heapq.heapify(h);out=[]
    while h:
        u=heapq.heappop(h);out.append(u)
        for v in adj[u]:
            deg[v]-=1
            if not deg[v]:heapq.heappush(h,v)
    return out if len(out)==n else []


class Solution:
    def prerequisiteOrder(self, n, edges):
        return _solve(n, edges)
