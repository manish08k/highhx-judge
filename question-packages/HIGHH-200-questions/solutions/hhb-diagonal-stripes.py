"""Reference solution: Diagonal Stripe Fabric
Time: O(rows · cols)   Space: O(1)
"""
def _solve(fabric):
    return all(a[:-1]==b[1:] for a,b in zip(fabric,fabric[1:]))


class Solution:
    def diagonalStripes(self, fabric):
        return _solve(fabric)
