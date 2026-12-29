"""Reference solution: K Nearest Kiosks
Time: O(n log n)   Space: O(n)
"""
def _solve(kiosks,k):
    return sorted(kiosks,key=lambda p:(p[0]*p[0]+p[1]*p[1],p[0],p[1]))[:k]


class Solution:
    def nearestKiosks(self, kiosks, k):
        return _solve(kiosks, k)
