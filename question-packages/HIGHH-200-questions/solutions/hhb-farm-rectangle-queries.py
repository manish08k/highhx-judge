"""Reference solution: Harvest Rectangle Queries
Time: O(rows · cols + q)   Space: O(rows · cols)
"""
def _solve(field,corners):
    R,C=len(field),len(field[0])
    P=[[0]*(C+1) for _ in range(R+1)]
    for i in range(R):
        for j in range(C):P[i+1][j+1]=P[i][j+1]+P[i+1][j]-P[i][j]+field[i][j]
    out=[]
    for i in range(0,len(corners),4):
        r1,c1,r2,c2=corners[i:i+4]
        if r1>r2:r1,r2=r2,r1
        if c1>c2:c1,c2=c2,c1
        out.append(P[r2+1][c2+1]-P[r1][c2+1]-P[r2+1][c1]+P[r1][c1])
    return out


class Solution:
    def farmRectangleQueries(self, field, corners):
        return _solve(field, corners)
