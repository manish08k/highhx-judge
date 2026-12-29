"""Reference solution: Best XOR With A Capped Partner
Time: O((n + q) · 30 · log n)   Space: O(n)
"""
def _solve(keys,queries):
    import bisect
    s=sorted(set(keys));out=[]
    for x,cap in queries:
        hi=bisect.bisect_right(s,cap);lo=0
        if not hi:out.append(-1);continue
        pre=0
        for bit in range(29,-1,-1):
            split=bisect.bisect_left(s,pre|1<<bit,lo,hi)
            if x>>bit&1:
                if split>lo:hi=split
                else:lo=split;pre|=1<<bit
            else:
                if split<hi:lo=split;pre|=1<<bit
                else:hi=split
        out.append(x^s[lo])
    return out


class Solution:
    def maxXorUnderCap(self, keys, queries):
        return _solve(keys, queries)
