"""Reference solution: Hubs Whose Failure Splits The Network
Time: O(n + m)   Space: O(n + m)
"""
def _solve(n,edges):
    g=[[] for _ in range(n)]
    for u,v in edges:g[u].append(v);g[v].append(u)
    disc=[0]*n;low=[0]*n;t=0;cut=set()
    for s in range(n):
        if disc[s]:continue
        t+=1;disc[s]=low[s]=t;kids=0;st=[(s,-1,iter(g[s]))]
        while st:
            u,p,it=st[-1]
            for v in it:
                if not disc[v]:
                    t+=1;disc[v]=low[v]=t;st.append((v,u,iter(g[v])));break
                if v!=p and disc[v]<low[u]:low[u]=disc[v]
            else:
                st.pop()
                if p>=0:
                    low[p]=min(low[p],low[u])
                    if p==s:kids+=1
                    elif low[u]>=disc[p]:cut.add(p)
        if kids>1:cut.add(s)
    return sorted(cut)


class Solution:
    def hubFailures(self, n, edges):
        return _solve(n, edges)
