"""Reference solution: Colony After Several Generations
Time: O(generations · rows · cols)   Space: O(rows · cols)
"""
def _solve(colony,generations):
    R,C=len(colony),len(colony[0]);g=colony
    for _ in range(generations):
        h=[]
        for i in range(R):
            rows=g[max(0,i-1):i+2];row=[]
            for j in range(C):
                s=0
                for r in rows:s+=sum(r[max(0,j-1):j+2])
                row.append(1 if s==3 or (s==4 and g[i][j]) else 0)
            h.append(row)
        g=h
    return g


class Solution:
    def colonyGenerations(self, colony, generations):
        return _solve(colony, generations)
