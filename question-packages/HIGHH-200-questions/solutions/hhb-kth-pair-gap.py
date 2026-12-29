"""Reference solution: K-th Smallest Pair Gap
Time: O(n log n + n log R)   Space: O(n)
"""
def _solve(points,k):
    a=sorted(points);lo,hi=0,a[-1]-a[0]
    while lo<hi:
        m=(lo+hi)//2;l=c=0
        for r,x in enumerate(a):
            while x-a[l]>m:l+=1
            c+=r-l
        if c>=k:hi=m
        else:lo=m+1
    return lo


class Solution:
    def kthPairGap(self, points, k):
        return _solve(points, k)
