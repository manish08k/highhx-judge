"""Reference solution: Raise Serials Until Unique
Time: O(n log n)   Space: O(n)
"""
def _solve(serials):
    prev=-1;t=0
    for x in sorted(serials):
        y=max(x,prev+1);t+=y-x;prev=y
    return t


class Solution:
    def distinctSerials(self, serials):
        return _solve(serials)
