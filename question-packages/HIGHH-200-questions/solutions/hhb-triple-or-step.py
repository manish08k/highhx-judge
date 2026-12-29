"""Reference solution: Divide By Three First
Time: O(log n)   Space: O(1)
"""
def _solve(n):
    c=0
    while n>1:
        if n%3==0:n//=3
        elif n%2==0:n//=2
        else:n-=1
        c+=1
    return c


class Solution:
    def tripleOrStep(self, n):
        return _solve(n)
