"""Reference solution: Sizes Of Mutual Reach Groups
Time: O(n + m)   Space: O(n + m)
"""
def _solve(n,edges):
    g=[[] for _ in range(n)];r=[[] for _ in range(n)]
    for u,v in edges:g[u].append(v);r[v].append(u)
    seen=[False]*n;order=[]
    for s in range(n):
        if seen[s]:continue
        seen[s]=True;st=[(s,iter(g[s]))]
        while st:
            u,it=st[-1]
            for v in it:
                if not seen[v]:seen[v]=True;st.append((v,iter(g[v])));break
            else:st.pop();order.append(u)
    done=[False]*n;out=[]
    for s in reversed(order):
        if done[s]:continue
        done[s]=True;st=[s];c=0
        while st:
            u=st.pop();c+=1
            for v in r[u]:
                if not done[v]:done[v]=True;st.append(v)
        out.append(c)
    return sorted(out,reverse=True)


class Solution:
    def mutualReachGroups(self, n, edges):
        return _solve(n, edges)
