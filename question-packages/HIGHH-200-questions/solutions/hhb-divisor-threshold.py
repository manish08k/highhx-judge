"""Reference solution: Smallest Batch Size For A Budget
Time: O(n log max)   Space: O(1)
"""
def _solve(orders,budget):
    lo,hi=1,max(orders)
    while lo<hi:
        m=(lo+hi)//2
        if sum((x+m-1)//m for x in orders)<=budget:hi=m
        else:lo=m+1
    return lo


class Solution:
    def divisorThreshold(self, orders, budget):
        return _solve(orders, budget)
