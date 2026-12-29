"""Reference solution: Count Products Of Two Primes
Time: O(n log log n)   Space: O(n)
"""
def _solve(limit):
    import bisect
    n=limit//2+1;s=bytearray([1])*(n+1);s[0:2]=b'\0\0'
    for i in range(2,int(n**.5)+1):
        if s[i]:s[i*i::i]=bytes(len(s[i*i::i]))
    ps=[i for i in range(n+1) if s[i]];t=0
    for i,p in enumerate(ps):
        if p*p>limit:break
        t+=bisect.bisect_right(ps,limit//p)-i
    return t


class Solution:
    def semiprimeCensus(self, limit):
        return _solve(limit)
