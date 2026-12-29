"""Reference solution: Longest Spell Between Rains
Time: O(n)   Space: O(1)
"""
def _solve(rain):
    last=-1;best=0
    for i,x in enumerate(rain):
        if x:
            if last>=0:best=max(best,i-last-1)
            last=i
    return best


class Solution:
    def longestDrySpell(self, rain):
        return _solve(rain)
