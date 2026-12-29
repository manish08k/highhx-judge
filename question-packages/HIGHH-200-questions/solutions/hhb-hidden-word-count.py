"""Reference solution: Count Hidden Spellings
Time: O(|page| · |word|)   Space: O(|word|)
"""
MOD = 1000000007

def _solve(page,word):
    f=[1]+[0]*len(word)
    for c in page:
        for j in range(len(word),0,-1):
            if word[j-1]==c:f[j]=(f[j]+f[j-1])%MOD
    return f[-1]


class Solution:
    def hiddenWordCount(self, page, word):
        return _solve(page, word)
