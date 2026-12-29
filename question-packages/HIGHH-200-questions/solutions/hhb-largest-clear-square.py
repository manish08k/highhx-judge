"""Reference solution: Largest Clear Square Plot
Time: O(rows · cols)   Space: O(cols)
"""
def _solve(land):
    c=len(land[0]);f=[0]*(c+1);best=0
    for row in land:
        diag=0
        for j in range(1,c+1):
            t=f[j]
            f[j]=1+min(t,f[j-1],diag) if row[j-1] else 0
            diag=t
            if f[j]>best:best=f[j]
    return best*best


class Solution:
    def largestClearSquare(self, land):
        return _solve(land)
