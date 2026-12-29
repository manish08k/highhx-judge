"""Reference solution: Count The Lit Segments
Time: O(n)   Space: O(1)
"""
def _solve(lamps):
    return sum(x==1 and (i==0 or lamps[i-1]==0) for i,x in enumerate(lamps))


class Solution:
    def litSegments(self, lamps):
        return _solve(lamps)
