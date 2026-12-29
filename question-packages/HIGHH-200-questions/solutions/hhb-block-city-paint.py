"""Reference solution: Painting The Block City
Time: O(rows · cols)   Space: O(rows · cols)
"""
def _solve(heights):
    c=len(heights[0]);g=[[0]*(c+2)]+[[0]+r+[0] for r in heights]+[[0]*(c+2)]
    s=sum(x>0 for r in heights for x in r)
    for r in g:s+=sum(abs(a-b) for a,b in zip(r,r[1:]))
    for r,t in zip(g,g[1:]):s+=sum(abs(a-b) for a,b in zip(r,t))
    return s


class Solution:
    def blockCityPaint(self, heights):
        return _solve(heights)
