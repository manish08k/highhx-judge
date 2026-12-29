"""Reference solution: Angle Between Clock Hands
Time: O(1)   Space: O(1)
"""
def _solve(minute):
    d=11*minute%720
    return min(d,720-d)


class Solution:
    def halfDegreeClock(self, minute):
        return _solve(minute)
