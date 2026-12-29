"""Reference solution: Widest Banner Between Poles
Time: O(n)   Space: O(1)
"""
def _solve(poles):
    i,j=0,len(poles)-1;best=0
    while i<j:
        best=max(best,(j-i)*min(poles[i],poles[j]))
        if poles[i]<poles[j]:i+=1
        else:j-=1
    return best


class Solution:
    def billboardPoles(self, poles):
        return _solve(poles)
