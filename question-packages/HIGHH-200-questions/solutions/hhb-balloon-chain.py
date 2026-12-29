"""Reference solution: Popping The Lantern Chain
Time: O(n³)   Space: O(n²)
"""
def _solve(lanterns):
    v=[1]+lanterns+[1];m=len(v);d=[[0]*m for _ in range(m)]
    for w in range(2,m):
        for i in range(m-w):
            j=i+w;p=v[i]*v[j]
            d[i][j]=max(d[i][k]+p*v[k]+d[k][j] for k in range(i+1,j))
    return d[0][-1]


class Solution:
    def balloonChain(self, lanterns):
        return _solve(lanterns)
