"""Reference solution: K-th Smallest Block Total
Time: O(n log S)   Space: O(1)
"""
def _solve(costs,k):
    lo,hi=1,sum(costs)
    while lo<hi:
        m=(lo+hi)//2;l=s=c=0
        for r,x in enumerate(costs):
            s+=x
            while s>m:s-=costs[l];l+=1
            c+=r-l+1
        if c>=k:hi=m
        else:lo=m+1
    return lo


class Solution:
    def subarraySumRank(self, costs, k):
        return _solve(costs, k)
