"""Reference solution: Garlands From Adjacent Blooms
Time: O(n log max)   Space: O(1)
"""
def _solve(bloom,garlands,size):
    if garlands*size>len(bloom):return -1
    lo,hi=min(bloom),max(bloom)
    while lo<hi:
        m=(lo+hi)//2;run=c=0
        for x in bloom:
            run=run+1 if x<=m else 0
            if run==size:c+=1;run=0
        if c>=garlands:hi=m
        else:lo=m+1
    return lo


class Solution:
    def garlandHarvest(self, bloom, garlands, size):
        return _solve(bloom, garlands, size)
