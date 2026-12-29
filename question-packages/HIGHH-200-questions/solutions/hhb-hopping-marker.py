"""Reference solution: Alternating Hop Marker
Time: O(1)   Space: O(1)
"""
def _solve(n,a,b):
    return n//2*(a-b)+(n%2)*a


class Solution:
    def hoppingMarker(self, n, a, b):
        return _solve(n, a, b)
