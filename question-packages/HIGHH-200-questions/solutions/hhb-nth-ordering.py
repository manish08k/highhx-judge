"""Reference solution: The K-th Arrangement In Order
Time: O(n²)   Space: O(n)
"""
def _solve(n,k):
    from math import factorial
    left=[chr(65+i) for i in range(n)];k-=1;out=''
    for i in range(n-1,-1,-1):
        q,k=divmod(k,factorial(i));out+=left.pop(q)
    return out


class Solution:
    def nthOrdering(self, n, k):
        return _solve(n, k)
