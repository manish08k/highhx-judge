"""Reference solution: Longest Odd-Ending Prefix
Time: O(n)   Space: O(n)
"""
def _solve(digits):
    return digits.rstrip('02468')


class Solution:
    def oddEndingPrefix(self, digits):
        return _solve(digits)
