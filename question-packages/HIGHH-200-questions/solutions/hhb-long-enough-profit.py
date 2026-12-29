"""Reference solution: Best Run Of At Least K Days
Time: O(n)   Space: O(n)
"""
def _solve(profit,k):
    p=[0]
    for x in profit:p.append(p[-1]+x)
    low=0;best=p[k]
    for j in range(k,len(p)):
        low=min(low,p[j-k]);best=max(best,p[j]-low)
    return best


class Solution:
    def longEnoughProfit(self, profit, k):
        return _solve(profit, k)
