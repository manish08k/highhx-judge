"""Reference solution: Make Letter Counts Distinct
Time: O(n + 26²)   Space: O(1)
"""
def _solve(text):
    from collections import Counter
    used=set();d=0
    for v in Counter(text).values():
        while v and v in used:v-=1;d+=1
        used.add(v)
    return d


class Solution:
    def uniqueFrequencies(self, text):
        return _solve(text)
