"""Reference solution: Payable Shift Blocks
Time: O(n)   Space: O(min(n, unit))
"""
def _solve(minutes,unit):
    c={0:1};s=n=0
    for x in minutes:
        s=(s+x)%unit;n+=c.get(s,0);c[s]=c.get(s,0)+1
    return n


class Solution:
    def shiftGroupSums(self, minutes, unit):
        return _solve(minutes, unit)
