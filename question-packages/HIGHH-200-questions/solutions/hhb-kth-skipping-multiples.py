"""Reference solution: Counting Past The Skipped Numbers
Time: O(1)   Space: O(1)
"""
def _solve(d,k):
    return k+(k-1)//(d-1)


class Solution:
    def kthSkippingMultiples(self, d, k):
        return _solve(d, k)
