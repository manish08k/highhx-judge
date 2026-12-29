"""Reference solution: Echo Within A Window
Time: O(n)   Space: O(n)
"""
def _solve(beeps,k):
    last={}
    for i,x in enumerate(beeps):
        if x in last and i-last[x]<=k:return True
        last[x]=i
    return False


class Solution:
    def echoWithinWindow(self, beeps, k):
        return _solve(beeps, k)
