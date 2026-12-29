"""Reference solution: Cheapest Ride With Limited Transfers
Time: O(stops · m)   Space: O(n)
"""
def _solve(n,edges,stops):
    INF=10**12;d=[INF]*n;d[0]=0
    for _ in range(stops+1):
        e=d[:]
        for u,v,w in edges:
            if d[u]+w<e[v]:e[v]=d[u]+w
        if e==d:break
        d=e
    return d[-1] if d[-1]<INF else -1


class Solution:
    def limitedTransferFare(self, n, edges, stops):
        return _solve(n, edges, stops)
