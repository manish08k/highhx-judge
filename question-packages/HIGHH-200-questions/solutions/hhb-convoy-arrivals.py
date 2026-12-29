"""Reference solution: Convoys On A One-Lane Road
Time: O(n log n)   Space: O(n)
"""
def _solve(target,positions,speeds):
    bt=0;bs=1;c=0
    for p,s in sorted(zip(positions,speeds),reverse=True):
        d=target-p
        if d*bs>bt*s:c+=1;bt,bs=d,s
    return c


class Solution:
    def convoyArrivals(self, target, positions, speeds):
        return _solve(target, positions, speeds)
