"""Reference solution: Longest Mirrored Message
Time: O(n²)   Space: O(n)
"""
def _solve(message):
    t=message[::-1];f=[0]*(len(t)+1)
    for c in message:
        diag=0
        for j,d in enumerate(t,1):
            up=f[j]
            if c==d:f[j]=diag+1
            elif f[j-1]>up:f[j]=f[j-1]
            diag=up
    return f[-1]


class Solution:
    def longestMirroredSubsequence(self, message):
        return _solve(message)
