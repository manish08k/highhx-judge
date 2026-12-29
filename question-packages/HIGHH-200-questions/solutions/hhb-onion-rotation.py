"""Reference solution: Rotate Every Ring Of The Grid
Time: O(rows · cols)   Space: O(rows · cols)
"""
def _solve(grid,shift):
    R,C=len(grid),len(grid[0]);out=[r[:] for r in grid]
    for k in range((min(R,C)+1)//2):
        t,l,bt,rt=k,k,R-1-k,C-1-k
        if t==bt:ring=[(t,j) for j in range(l,rt+1)]
        elif l==rt:ring=[(i,l) for i in range(t,bt+1)]
        else:ring=[(t,j) for j in range(l,rt)]+[(i,rt) for i in range(t,bt)]+[(bt,j) for j in range(rt,l,-1)]+[(i,l) for i in range(bt,t,-1)]
        n=len(ring)
        for idx,(i,j) in enumerate(ring):
            x,y=ring[(idx+shift)%n];out[x][y]=grid[i][j]
    return out


class Solution:
    def onionRotation(self, grid, shift):
        return _solve(grid, shift)
