"""Reference solution: Signs That Reach The Balance
Time: O(n · total)   Space: O(total)
"""
MOD = 1000000007

def _solve(amounts,balance):
    t=sum(amounts)
    if abs(balance)>t or (t+balance)%2:return 0
    g=(t+balance)//2;f=[1]+[0]*g
    for x in amounts:
        for s in range(g,x-1,-1):f[s]=(f[s]+f[s-x])%MOD
    return f[g]


class Solution:
    def signAssignments(self, amounts, balance):
        return _solve(amounts, balance)
