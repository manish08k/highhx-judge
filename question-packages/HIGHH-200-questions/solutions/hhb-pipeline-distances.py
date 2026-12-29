"""Reference solution: Distances Between Pipeline Junctions
Time: O((n + q) log n)   Space: O(n)
"""
def _solve(n,edges,queries):
    g=[[] for _ in range(n)]
    for u,v,w in edges:g[u].append((v,w));g[v].append((u,w))
    par=[-1]*n;dep=[0]*n;lv=[0]*n;order=[0]
    for u in order:
        for v,w in g[u]:
            if v!=par[u]:par[v]=u;dep[v]=dep[u]+w;lv[v]=lv[u]+1;order.append(v)
    size=[1]*n;heavy=[-1]*n
    for u in reversed(order[1:]):
        p=par[u];size[p]+=size[u]
        if heavy[p]<0 or size[u]>size[heavy[p]]:heavy[p]=u
    head=[0]*n
    for u in order[1:]:head[u]=head[par[u]] if heavy[par[u]]==u else u
    out=[]
    for a,b in queries:
        x,y=a,b
        while head[x]!=head[y]:
            if lv[head[x]]<lv[head[y]]:x,y=y,x
            x=par[head[x]]
        c=x if lv[x]<lv[y] else y
        out.append(dep[a]+dep[b]-2*dep[c])
    return out


class Solution:
    def pipelineDistances(self, n, edges, queries):
        return _solve(n, edges, queries)
