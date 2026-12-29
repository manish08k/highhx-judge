"""Reference solution: Printer Fleet Deadline
Time: O(n log(min rate · pages))   Space: O(1)
"""
def _solve(rates,pages):
    lo,hi=1,min(rates)*pages
    while lo<hi:
        m=(lo+hi)//2
        if sum(m//r for r in rates)>=pages:hi=m
        else:lo=m+1
    return lo


class Solution:
    def printerFleet(self, rates, pages):
        return _solve(rates, pages)
