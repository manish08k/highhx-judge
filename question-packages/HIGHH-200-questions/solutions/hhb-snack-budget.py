"""Reference solution: Snacks Within Budget
Time: O(n log n)   Space: O(n)
"""
def _solve(prices,budget):
    n=0
    for p in sorted(prices):
        if p>budget:break
        budget-=p;n+=1
    return n


class Solution:
    def snackBudget(self, prices, budget):
        return _solve(prices, budget)
