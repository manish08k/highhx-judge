"""Reference solution: Tiling A Two-Wide Hallway
Time: O(n)   Space: O(1)
"""
MOD = 1000000007

def _solve(length):
    a,b,c=1,1,2
    if length<2:return 1
    for _ in range(length-2):a,b,c=b,c,(2*c+a)%MOD
    return c


class Solution:
    def dominoHallway(self, length):
        return _solve(length)
