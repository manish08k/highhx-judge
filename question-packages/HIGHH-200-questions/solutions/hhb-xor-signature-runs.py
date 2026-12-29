"""Reference solution: Runs Matching An XOR Signature
Time: O(n)   Space: O(n)
"""
def _solve(packets,signature):
    c={0:1};p=n=0
    for x in packets:
        p^=x;n+=c.get(p^signature,0);c[p]=c.get(p,0)+1
    return n


class Solution:
    def xorSignatureRuns(self, packets, signature):
        return _solve(packets, signature)
