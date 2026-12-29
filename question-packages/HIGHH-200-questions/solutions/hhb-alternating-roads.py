"""Reference solution: Walk With Alternating Road Colours
Time: O(n + m)   Space: O(n + m)
"""
def _solve(n,roads):
    g=[[[],[]] for _ in range(n)]
    for u,v,c in roads:g[u][c].append(v)
    d=[[-1,-1] for _ in range(n)];d[0]=[0,0];q=[(0,0),(0,1)]
    for u,c in q:
        for v in g[u][1-c]:
            if d[v][1-c]<0:d[v][1-c]=d[u][c]+1;q.append((v,1-c))
    return [min([x for x in p if x>=0],default=-1) for p in d]


class Solution:
    def alternatingRoads(self, n, roads):
        return _solve(n, roads)
