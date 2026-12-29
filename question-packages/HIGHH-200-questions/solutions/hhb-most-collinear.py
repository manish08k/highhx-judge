"""Reference solution: Most Towers On One Straight Line
Time: O(n² log C)   Space: O(n)
"""
def _solve(towers):
    from math import gcd
    best=0;n=len(towers)
    for i in range(n):
        x,y=towers[i]
        if n-i<=best:break
        c={};same=1;top=0
        for u,v in towers[i+1:]:
            dx,dy=u-x,v-y
            if not dx and not dy:same+=1;continue
            g=gcd(dx,dy)
            dx//=g;dy//=g
            if dx<0 or (dx==0 and dy<0):dx,dy=-dx,-dy
            k=(dx,dy);c[k]=m=c.get(k,0)+1
            if m>top:top=m
        best=max(best,same+top)
    return best


class Solution:
    def mostCollinear(self, towers):
        return _solve(towers)
