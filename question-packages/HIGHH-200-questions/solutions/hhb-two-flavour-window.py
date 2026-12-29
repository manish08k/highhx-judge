"""Reference solution: Longest Stretch With Few Kinds
Time: O(n)   Space: O(k)
"""
def _solve(belt,k):
    c={};l=best=0
    for r,x in enumerate(belt):
        c[x]=c.get(x,0)+1
        while len(c)>k:
            y=belt[l];c[y]-=1
            if not c[y]:del c[y]
            l+=1
        best=max(best,r-l+1)
    return best


class Solution:
    def twoFlavourWindow(self, belt, k):
        return _solve(belt, k)
