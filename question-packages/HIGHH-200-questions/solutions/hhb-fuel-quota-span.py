"""Reference solution: Shortest Span Meeting A Quota
Time: O(n)   Space: O(1)
"""
def _solve(yields,quota):
    l=s=0;best=10**9
    for r,x in enumerate(yields):
        s+=x
        while s>=quota:
            best=min(best,r-l+1);s-=yields[l];l+=1
    return best if best<10**9 else 0


class Solution:
    def fuelQuotaSpan(self, yields, quota):
        return _solve(yields, quota)
