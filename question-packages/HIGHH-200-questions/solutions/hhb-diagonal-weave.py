"""Reference solution: Read The Grid In A Diagonal Weave
Time: O(rows · cols)   Space: O(rows · cols)
"""
def _solve(grid):
    d=[[] for _ in range(len(grid)+len(grid[0])-1)]
    for i,r in enumerate(grid):
        for j,v in enumerate(r):d[i+j].append(v)
    return [v for s,g in enumerate(d) for v in (g if s%2 else g[::-1])]


class Solution:
    def diagonalWeave(self, grid):
        return _solve(grid)
