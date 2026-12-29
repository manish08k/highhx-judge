"""Reference solution: Longest Uptime After Patching
Time: O(n)   Space: O(1)
"""
def _solve(status,k):
    l=z=best=0
    for r,x in enumerate(status):
        z+=1-x
        while z>k:z-=1-status[l];l+=1
        best=max(best,r-l+1)
    return best


class Solution:
    def patchKOutages(self, status, k):
        return _solve(status, k)
