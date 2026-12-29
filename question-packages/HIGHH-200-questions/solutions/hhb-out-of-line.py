"""Reference solution: Students Out Of Line
Time: O(n log n)   Space: O(n)
"""
def _solve(heights):
    return sum(a!=b for a,b in zip(heights,sorted(heights)))


class Solution:
    def outOfLine(self, heights):
        return _solve(heights)
