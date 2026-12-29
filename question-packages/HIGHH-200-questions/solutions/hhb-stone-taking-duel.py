"""Reference solution: The Doubling Stone Duel
Time: O(n³)   Space: O(n²)
"""
def _solve(piles):
    n=len(piles);s=[0]*(n+1)
    for i in range(n-1,-1,-1):s[i]=s[i+1]+piles[i]
    f=[[0]*(n+1) for _ in range(n+1)]
    for i in range(n-1,-1,-1):
        for m in range(1,n+1):
            if 2*m>=n-i:f[i][m]=s[i]
            else:f[i][m]=s[i]-min(f[i+x][max(m,x)] for x in range(1,2*m+1))
    return f[0][1]


class Solution:
    def stoneTakingDuel(self, piles):
        return _solve(piles)
