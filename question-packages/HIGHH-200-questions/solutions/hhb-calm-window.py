"""Reference solution: Longest Calm Period
Time: O(n)   Space: O(n)
"""
def _solve(wind,limit):
    from collections import deque
    hi,lo=deque(),deque();l=best=0
    for r,x in enumerate(wind):
        while hi and wind[hi[-1]]<=x:hi.pop()
        while lo and wind[lo[-1]]>=x:lo.pop()
        hi.append(r);lo.append(r)
        while wind[hi[0]]-wind[lo[0]]>limit:
            l+=1
            if hi[0]<l:hi.popleft()
            if lo[0]<l:lo.popleft()
        best=max(best,r-l+1)
    return best


class Solution:
    def calmWindow(self, wind, limit):
        return _solve(wind, limit)
