"""Reference solution: Common Free Hours
Time: O(min(n, m))   Space: O(1)
"""
def _solve(first,second):
    return sum(a==b=='.' for a,b in zip(first,second))


class Solution:
    def sharedFreeSlots(self, first, second):
        return _solve(first, second)
