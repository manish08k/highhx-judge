"""Reference solution: K-th Unassigned Locker
Time: O(log n)   Space: O(1)
"""
def _solve(assigned,k):
    lo,hi=0,len(assigned)
    while lo<hi:
        m=(lo+hi)//2
        if assigned[m]-m-1<k:lo=m+1
        else:hi=m
    return k+lo


class Solution:
    def kthMissingLocker(self, assigned, k):
        return _solve(assigned, k)
