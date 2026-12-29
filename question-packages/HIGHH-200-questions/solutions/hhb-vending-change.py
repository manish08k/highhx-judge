"""Reference solution: Exact Change Only
Time: O(n)   Space: O(1)
"""
def _solve(payments):
    f=t=0
    for i,p in enumerate(payments):
        if p==5:f+=1
        elif p==10:
            if not f:return i
            f-=1;t+=1
        else:
            if t and f:t-=1;f-=1
            elif f>=3:f-=3
            else:return i
    return -1


class Solution:
    def vendingChange(self, payments):
        return _solve(payments)
