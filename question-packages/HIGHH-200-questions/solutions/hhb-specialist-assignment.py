"""Reference solution: Assign Specialists To Tasks
Time: O(n · 2^n)   Space: O(2^n)
"""
def _solve(cost):
    n=len(cost);INF=10**9;f=[INF]*(1<<n);f[0]=0
    for m in range((1<<n)-1):
        row=cost[bin(m).count('1')];v=f[m]
        for j in range(n):
            if not m>>j&1:
                k=m|1<<j
                if v+row[j]<f[k]:f[k]=v+row[j]
    return f[-1]


class Solution:
    def specialistAssignment(self, cost):
        return _solve(cost)
