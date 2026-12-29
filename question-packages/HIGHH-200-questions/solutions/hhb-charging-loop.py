"""Reference solution: Electric Loop Start Station
Time: O(n)   Space: O(1)
"""
def _solve(gain,cost):
    total=run=start=0
    for i,(g,c) in enumerate(zip(gain,cost)):
        total+=g-c;run+=g-c
        if run<0:start=i+1;run=0
    return start if total>=0 else -1


class Solution:
    def chargingLoop(self, gain, cost):
        return _solve(gain, cost)
