"""Reference solution: K-th Entry Of The Multiplication Table
Time: O(rows · log(rows · cols))   Space: O(1)
"""
def _solve(rows,cols,k):
    lo,hi=1,rows*cols
    while lo<hi:
        m=(lo+hi)//2
        if sum(min(cols,m//i) for i in range(1,rows+1))>=k:hi=m
        else:lo=m+1
    return lo


class Solution:
    def tableKth(self, rows, cols, k):
        return _solve(rows, cols, k)
