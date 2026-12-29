"""Reference solution: Fill The Cargo Bay
Time: O(n log n)   Space: O(n)
"""
def _solve(lots,slots):
    t=0
    for n,u in sorted(lots,key=lambda x:-x[1]):
        k=min(n,slots);t+=k*u;slots-=k
        if not slots:break
    return t


class Solution:
    def loadingDockUnits(self, lots, slots):
        return _solve(lots, slots)
