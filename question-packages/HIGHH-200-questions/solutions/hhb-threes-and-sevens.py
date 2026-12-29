"""Reference solution: Sum Of Multiples Of Three Or Seven
Time: O(1)   Space: O(1)
"""
def _solve(n):
    s=lambda k:k*(n//k)*(n//k+1)//2
    return s(3)+s(7)-s(21)


class Solution:
    def threesAndSevens(self, n):
        return _solve(n)
