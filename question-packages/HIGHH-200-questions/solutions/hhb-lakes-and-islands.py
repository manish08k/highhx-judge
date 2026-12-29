"""Reference solution: Sizes Of The Islands
Time: O(rows · cols)   Space: O(rows · cols)
"""
def _solve(chart):
    R,C=len(chart),len(chart[0]);g=[r[:] for r in chart];out=[]
    for i in range(R):
        for j in range(C):
            if g[i][j]:
                g[i][j]=0;st=[(i,j)];n=0
                while st:
                    x,y=st.pop();n+=1
                    for u,v in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                        if 0<=u<R and 0<=v<C and g[u][v]:g[u][v]=0;st.append((u,v))
                out.append(n)
    return sorted(out,reverse=True)


class Solution:
    def lakesAndIslands(self, chart):
        return _solve(chart)
