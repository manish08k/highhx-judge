"""Reference solution: Best Alternating Pick
Time: O(n)   Space: O(1)
"""
def _solve(values):
    odd=even=0
    for v in values:odd,even=max(odd,even+v),max(even,odd-v)
    return odd


class Solution:
    def alternatingCollection(self, values):
        return _solve(values)
