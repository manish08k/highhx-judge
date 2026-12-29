"""Reference solution: Cheapest Log Cutting Plan
Time: O(m³)   Space: O(m²)
"""
def _solve(length,marks):
    p=[0]+sorted(marks)+[length];m=len(p)
    d=[[0]*m for _ in range(m)]
    for w in range(2,m):
        for i in range(m-w):
            j=i+w
            d[i][j]=p[j]-p[i]+min(d[i][k]+d[k][j] for k in range(i+1,j))
    return d[0][-1]


class Solution:
    def logCuttingPlan(self, length, marks):
        return _solve(length, marks)
