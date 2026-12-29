"""Reference solution: Shortest Patrol Of Every Post
Time: O(n² · 2^n)   Space: O(n · 2^n)
"""
def _solve(n,edges):
    g=[[] for _ in range(n)]
    for u,v in edges:g[u].append(v);g[v].append(u)
    full=(1<<n)-1
    front=[(i,1<<i) for i in range(n)];seen=set(front);d=0
    while True:
        nxt=[]
        for u,m in front:
            if m==full:return d
            for v in g[u]:
                s=(v,m|1<<v)
                if s not in seen:seen.add(s);nxt.append(s)
        front=nxt;d+=1


class Solution:
    def patrolAllPosts(self, n, edges):
        return _solve(n, edges)
