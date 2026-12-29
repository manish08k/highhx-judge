"""Reference solution: Thermostat With Hysteresis
Time: O(n)   Space: O(1)
"""
def _solve(readings,low,high):
    on=False;n=0
    for t in readings:
        if (t>high) if on else (t<low):on=not on;n+=1
    return n


class Solution:
    def hysteresisThermostat(self, readings, low, high):
        return _solve(readings, low, high)
