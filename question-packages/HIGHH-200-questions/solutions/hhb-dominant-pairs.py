"""Reference solution: Pairs Where Earlier Doubles Later
Time: O(n log n)   Space: O(n)
"""
def _solve(volumes):
    def go(a):
        if len(a)<2:return a,0
        m=len(a)//2
        l,x=go(a[:m]);r,y=go(a[m:]);c=x+y;j=0
        for v in l:
            while j<len(r) and v>2*r[j]:j+=1
            c+=j
        return sorted(l+r),c
    return go(volumes)[1]


class Solution:
    def dominantPairs(self, volumes):
        return _solve(volumes)
