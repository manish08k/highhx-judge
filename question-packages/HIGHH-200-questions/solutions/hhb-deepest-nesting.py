"""Reference solution: Deepest Nesting Level
Time: O(n)   Space: O(1)
"""
def _solve(expr):
    d=best=0
    for c in expr:
        if c=='(':d+=1;best=max(best,d)
        elif c==')':
            d-=1
            if d<0:return -1
    return best if d==0 else -1


class Solution:
    def deepestNesting(self, expr):
        return _solve(expr)
