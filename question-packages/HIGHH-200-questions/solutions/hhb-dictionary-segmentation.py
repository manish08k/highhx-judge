"""Reference solution: Count Label Segmentations
Time: O(n · L²)   Space: O(n + dictionary)
"""
MOD = 1000000007

def _solve(label,parts):
    s=set(parts);f=[1]+[0]*len(label)
    for i in range(1,len(f)):
        f[i]=sum(f[i-L] for L in range(1,min(8,i)+1) if label[i-L:i] in s)%MOD
    return f[-1]


class Solution:
    def dictionarySegmentation(self, label, parts):
        return _solve(label, parts)
