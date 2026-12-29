"""Reference solution: Half Load Marker
Time: O(n)   Space: O(1)
"""
def _solve(loads):
    t=sum(loads);p=0
    for i,x in enumerate(loads):
        p+=x
        if 2*p>t:return i


class Solution:
    def halfLoadMarker(self, loads):
        return _solve(loads)
