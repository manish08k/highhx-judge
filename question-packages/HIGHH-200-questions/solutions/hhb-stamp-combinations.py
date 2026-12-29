"""Reference solution: Count Postage Combinations
Time: O(k · postage)   Space: O(postage)
"""
MOD = 1000000007

def _solve(stamps,postage):
    f=[1]+[0]*postage
    for v in stamps:
        for s in range(v,postage+1):f[s]=(f[s]+f[s-v])%MOD
    return f[postage]


class Solution:
    def stampCombinations(self, stamps, postage):
        return _solve(stamps, postage)
