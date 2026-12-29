"""Reference solution: Numbers Without Twin Digits
Time: O(digits · 10)   Space: O(digits)
"""
def _solve(low,high):
    def count(n):
        if n<0:return 0
        s=str(n);L=len(s);t=1
        for k in range(1,L):t+=9**k
        prev=-1
        for i,c in enumerate(s):
            d=int(c);start=1 if i==0 else 0
            for x in range(start,d):
                if x!=prev:t+=9**(L-1-i)
            if d==prev:return t
            prev=d
        return t+(1 if n>0 else 0)
    return count(high)-count(low-1)


class Solution:
    def repeatFreeNumbers(self, low, high):
        return _solve(low, high)
