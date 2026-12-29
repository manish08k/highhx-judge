"""Reference solution: Longest Equal Ribbons
Time: O(n log max)   Space: O(1)
"""
def _solve(ribbons,pieces):
    lo,hi=0,max(ribbons)
    while lo<hi:
        m=(lo+hi+1)//2
        if sum(r//m for r in ribbons)>=pieces:lo=m
        else:hi=m-1
    return lo


class Solution:
    def ribbonLengths(self, ribbons, pieces):
        return _solve(ribbons, pieces)
