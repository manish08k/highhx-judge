"""Reference solution: Night Shift Roster
Time: O(1)   Space: O(1)
"""
def _solve(staff,rest,day):
    o=(day-1)%(staff+rest)
    return o if o<staff else -1


class Solution:
    def rotatingRoster(self, staff, rest, day):
        return _solve(staff, rest, day)
