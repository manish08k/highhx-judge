"""Reference solution: Total Set Bits In A Range
Time: O(log high)   Space: O(1)
"""
def _solve(low,high):
    def f(n):
        t=0;i=0
        while (1<<i)<n:
            p=1<<(i+1);t+=n//p*(p//2)+max(0,n%p-p//2);i+=1
        return t
    return f(high+1)-f(low)


class Solution:
    def oneBitsLedger(self, low, high):
        return _solve(low, high)
