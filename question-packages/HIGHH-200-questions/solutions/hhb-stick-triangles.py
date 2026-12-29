"""Reference solution: Triangles From Sticks
Time: O(n²)   Space: O(n)
"""
def _solve(sticks):
    a=sorted(sticks);n=0
    for k in range(2,len(a)):
        i,j,c=0,k-1,a[k]
        while i<j:
            if a[i]+a[j]>c:n+=j-i;j-=1
            else:i+=1
    return n


class Solution:
    def stickTriangles(self, sticks):
        return _solve(sticks)
