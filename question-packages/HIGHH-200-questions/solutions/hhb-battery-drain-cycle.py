"""Reference solution: Battery Drain Cycle
Time: O(n)   Space: O(1)
"""
def _solve(charge,drain):
    s=sum(drain);c=(charge-1)//s
    left=charge-c*s;m=c*len(drain)
    for d in drain:
        m+=1;left-=d
        if left<=0:return m


class Solution:
    def batteryDrainCycle(self, charge, drain):
        return _solve(charge, drain)
