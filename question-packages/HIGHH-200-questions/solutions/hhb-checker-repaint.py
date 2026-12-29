"""Reference solution: Repaint To A Checkerboard
Time: O(rows · cols)   Space: O(1)
"""
def _solve(grid):
    r,c=len(grid),len(grid[0])
    m=sum(grid[i][j]!=(i+j)&1 for i in range(r) for j in range(c))
    return min(m,r*c-m)


class Solution:
    def checkerRepaint(self, grid):
        return _solve(grid)
