"""Reference solution: Fewest Cuts Into Palindromes
Time: O(n²)   Space: O(n)
"""
def _solve(ribbon):
    n=len(ribbon);f=[-1]+[10**9]*n
    for c in range(n):
        for l,r in ((c,c),(c,c+1)):
            while l>=0 and r<n and ribbon[l]==ribbon[r]:
                if f[l]+1<f[r+1]:f[r+1]=f[l]+1
                l-=1;r+=1
    return f[n]


class Solution:
    def palindromeSlices(self, ribbon):
        return _solve(ribbon)
