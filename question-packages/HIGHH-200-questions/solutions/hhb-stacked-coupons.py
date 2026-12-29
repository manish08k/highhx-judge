"""Reference solution: Stacked Percentage Coupons
Time: O(n)   Space: O(1)
"""
def _solve(price,coupons):
    for c in coupons:price=price*(100-c)//100
    return price


class Solution:
    def stackedCoupons(self, price, coupons):
        return _solve(price, coupons)
