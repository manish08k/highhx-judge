"""Reference solution: Numbers Divisible By Their Digit Sum
Time: O(n log n)   Space: O(1)
"""
def _solve(n):
    c=0
    for x in range(1,n+1):
        s=0;y=x
        while y:s+=y%10;y//=10
        c+=x%s==0
    return c


class Solution:
    def digitSumDivisible(self, n):
        return _solve(n)
