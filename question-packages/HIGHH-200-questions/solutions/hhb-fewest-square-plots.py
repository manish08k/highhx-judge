"""Reference solution: Fewest Square Plots
Time: O(√n)   Space: O(1)
"""
def _solve(area):
    from math import isqrt
    sq=lambda x:isqrt(x)**2==x
    if sq(area):return 1
    if any(sq(area-i*i) for i in range(1,isqrt(area)+1)):return 2
    m=area
    while m%4==0:m//=4
    return 4 if m%8==7 else 3


class Solution:
    def fewestSquarePlots(self, area):
        return _solve(area)
