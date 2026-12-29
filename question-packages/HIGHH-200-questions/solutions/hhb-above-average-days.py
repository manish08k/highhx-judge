"""Reference solution: Days Above The Average
Time: O(n)   Space: O(1)
"""
def _solve(temps):
    s,n=sum(temps),len(temps)
    return sum(x*n>s for x in temps)


class Solution:
    def aboveAverageDays(self, temps):
        return _solve(temps)
