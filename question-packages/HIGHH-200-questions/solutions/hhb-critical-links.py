"""Reference solution: Links Whose Failure Splits The Grid
Time: O(n + m)   Space: O(n + m)
"""
def _solve(n,edges):
    g=[[] for _ in range(n)]
    for i,(u,v) in enumerate(edges):g[u].append((v,i));g[v].append((u,i))
    disc=[0]*n;low=[0]*n;t=0;out=[]
    for s in range(n):
        if disc[s]:continue
        t+=1;disc[s]=low[s]=t;st=[(s,-1,iter(g[s]))]
        while st:
            u,pe,it=st[-1]
            for v,i in it:
                if i==pe:continue
                if not disc[v]:
                    t+=1;disc[v]=low[v]=t;st.append((v,i,iter(g[v])));break
                if disc[v]<low[u]:low[u]=disc[v]
            else:
                st.pop()
                if st:
                    p=st[-1][0]
                    if low[u]<low[p]:low[p]=low[u]
                    if low[u]>disc[p]:out.append(sorted((p,u)))
    return sorted(out)


class Solution:
    def criticalLinks(self, n, edges):
        return _solve(n, edges)
