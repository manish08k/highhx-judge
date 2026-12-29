"""Reference solution: Runs With A Small Product
Time: O(n)   Space: O(1)
"""
def _solve(factors,bound):
    if bound<=1:return 0
    p=1;l=n=0
    for r,x in enumerate(factors):
        p*=x
        while p>=bound:p//=factors[l];l+=1
        n+=r-l+1
    return n


class Solution:
    def boundedProductRuns(self, factors, bound):
        return _solve(factors, bound)
