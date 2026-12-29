"""Reference solution: Vitality Needed For The Vault Run
Time: O(rows · cols)   Space: O(cols)
"""
def _solve(vault):
    R,C=len(vault),len(vault[0]);INF=10**9;f=[INF]*(C+1);f[C-1]=1
    for i in range(R-1,-1,-1):
        for j in range(C-1,-1,-1):
            f[j]=max(1,min(f[j],f[j+1])-vault[i][j])
    return f[0]


class Solution:
    def dungeonVitality(self, vault):
        return _solve(vault)
