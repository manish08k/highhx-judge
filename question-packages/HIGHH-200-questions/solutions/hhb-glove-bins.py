"""Reference solution: Matching Glove Bins
Time: O(n + m)   Space: O(distinct sizes)
"""
def _solve(left,right):
    from collections import Counter
    a,b=Counter(left),Counter(right)
    return sum(min(v,b[k]) for k,v in a.items())


class Solution:
    def gloveBins(self, left, right):
        return _solve(left, right)
