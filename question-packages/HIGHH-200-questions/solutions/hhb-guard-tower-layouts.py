"""Reference solution: Guard Towers On A Broken Board
Time: O(n!)   Space: O(n)
"""
def _solve(n,blocked):
    bad=[0]*n
    for r,c in blocked:bad[r]|=1<<c
    full=(1<<n)-1
    def go(r,cols,d1,d2):
        if r==n:return 1
        free=full&~(cols|d1|d2|bad[r]);t=0
        while free:
            x=free&-free;free-=x
            t+=go(r+1,cols|x,(d1|x)<<1,(d2|x)>>1)
        return t
    return go(0,0,0,0)


class Solution:
    def guardTowerLayouts(self, n, blocked):
        return _solve(n, blocked)
