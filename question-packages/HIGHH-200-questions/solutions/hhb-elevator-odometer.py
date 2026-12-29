"""Reference solution: Elevator Odometer
Time: O(n)   Space: O(1)
"""
def _solve(start,requests):
    total=0
    for f in requests:
        total+=abs(f-start);start=f
    return total


class Solution:
    def elevatorOdometer(self, start, requests):
        return _solve(start, requests)
