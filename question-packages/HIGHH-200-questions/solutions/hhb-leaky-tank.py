"""Reference solution: Overflowing Rain Tank
Time: O(n)   Space: O(1)
"""
def _solve(inflow,capacity,leak):
    level=spill=0
    for x in inflow:
        level+=x
        if level>capacity:spill+=level-capacity;level=capacity
        level=max(0,level-leak)
    return spill


class Solution:
    def leakyTank(self, inflow, capacity, leak):
        return _solve(inflow, capacity, leak)
