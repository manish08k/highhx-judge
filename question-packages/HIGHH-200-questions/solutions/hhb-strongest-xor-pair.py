"""Reference solution: Most Different Pair Of Codes
Time: O(30 · n)   Space: O(n)
"""
def _solve(codes):
    best=0;mask=0
    for bit in range(29,-1,-1):
        mask|=1<<bit
        s={c&mask for c in codes};cand=best|1<<bit
        if any(p^cand in s for p in s):best=cand
    return best


class Solution:
    def strongestXorPair(self, codes):
        return _solve(codes)
