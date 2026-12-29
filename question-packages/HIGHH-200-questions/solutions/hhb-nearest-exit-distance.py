"""Reference solution: Distance To The Nearest Charger
Time: O(rows · cols)   Space: O(rows · cols)
"""
def _solve(floor):
    R,C=len(floor),len(floor[0])
    d=[[0 if v else -1 for v in r] for r in floor];q=[(i,j) for i in range(R) for j in range(C) if floor[i][j]]
    for i,j in q:
        for x,y in ((i+1,j),(i-1,j),(i,j+1),(i,j-1)):
            if 0<=x<R and 0<=y<C and d[x][y]<0:d[x][y]=d[i][j]+1;q.append((x,y))
    return d


class Solution:
    def nearestExitDistance(self, floor):
        return _solve(floor)
