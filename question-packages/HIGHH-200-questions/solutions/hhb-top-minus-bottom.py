"""Reference solution: Gap Between Best And Worst Groups
Time: O(n log n)   Space: O(n)
"""
def _solve(values,k):
    s=sorted(values)
    return sum(s[-k:])-sum(s[:k])


class Solution:
    def topMinusBottom(self, values, k):
        return _solve(values, k)
