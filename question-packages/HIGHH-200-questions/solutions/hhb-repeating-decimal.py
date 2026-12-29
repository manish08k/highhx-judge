"""Reference solution: Write The Exact Decimal
Time: O(denominator)   Space: O(denominator)
"""
def _solve(numerator,denominator):
    sign='-' if numerator*denominator<0 else ''
    n,d=abs(numerator),abs(denominator)
    q,r=divmod(n,d);out=sign+str(q)
    if not r:return out
    seen={};digits=[]
    while r and r not in seen:
        seen[r]=len(digits);r*=10;digits.append(str(r//d));r%=d
    if r:digits.insert(seen[r],'(');digits.append(')')
    return out+'.'+''.join(digits)


class Solution:
    def repeatingDecimal(self, numerator, denominator):
        return _solve(numerator, denominator)
