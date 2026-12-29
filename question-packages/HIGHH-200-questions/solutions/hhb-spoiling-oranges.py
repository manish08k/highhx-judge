"""Reference solution: Mould Spreading Through Crates
Time: O(rows · cols)   Space: O(rows · cols)
"""
def _solve(tray):
    from collections import deque
    R,C=len(tray),len(tray[0]);g=[r[:] for r in tray]
    q=deque((i,j,0) for i in range(R) for j in range(C) if g[i][j]==2);fresh=sum(r.count(1) for r in g);t=0
    while q:
        i,j,d=q.popleft();t=max(t,d)
        for x,y in ((i+1,j),(i-1,j),(i,j+1),(i,j-1)):
            if 0<=x<R and 0<=y<C and g[x][y]==1:g[x][y]=2;fresh-=1;q.append((x,y,d+1))
    return -1 if fresh else t


class Solution:
    def spoilingOranges(self, tray):
        return _solve(tray)
