"""Reference solution: Fields Cut Off From The Border
Time: O(rows · cols)   Space: O(rows · cols)
"""
def _solve(plot):
    R,C=len(plot),len(plot[0]);g=[r[:] for r in plot]
    st=[(i,j) for i in range(R) for j in range(C) if (i in (0,R-1) or j in (0,C-1)) and not g[i][j]]
    for i,j in st:g[i][j]=1
    while st:
        i,j=st.pop()
        for x,y in ((i+1,j),(i-1,j),(i,j+1),(i,j-1)):
            if 0<=x<R and 0<=y<C and not g[x][y]:g[x][y]=1;st.append((x,y))
    return sum(r.count(0) for r in g)


class Solution:
    def sealedRegions(self, plot):
        return _solve(plot)
