"""Reference solution: Empty Can Exchange
Time: O(1)   Space: O(1)
"""
def _solve(cans,rate):
    return cans+(cans-1)//(rate-1)


class Solution:
    def refillStation(self, cans, rate):
        return _solve(cans, rate)
