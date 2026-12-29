"""Reference solution: Cheapest Descent Through The Cave
Time: O(rows · cols)   Space: O(cols)
"""
def _solve(cave):
    f=cave[0]
    for row in cave[1:]:
        f=[v+min(f[max(0,j-1):j+2]) for j,v in enumerate(row)]
    return min(f)


class Solution:
    def caveDescent(self, cave):
        return _solve(cave)
