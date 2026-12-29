"""Reference solution: Cheapest Commuter Passes
Time: O(n log n)   Space: O(n)
"""
def _solve(days,prices):
    import bisect
    n=len(days);f=[0]*(n+1)
    for i in range(n-1,-1,-1):
        f[i]=min(c+f[bisect.bisect_left(days,days[i]+L)] for c,L in zip(prices,(1,7,30)))
    return f[0]


class Solution:
    def commuterPasses(self, days, prices):
        return _solve(days, prices)
