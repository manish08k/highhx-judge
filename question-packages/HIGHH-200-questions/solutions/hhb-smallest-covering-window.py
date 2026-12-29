"""Reference solution: Shortest Stretch Covering A Recipe
Time: O(n + m)   Space: O(alphabet)
"""
def _solve(stream,recipe):
    from collections import Counter
    need=Counter(recipe);miss=len(recipe);l=0;best=None
    for r,c in enumerate(stream):
        if need[c]>0:miss-=1
        need[c]-=1
        while miss==0:
            if best is None or r-l+1<best[1]-best[0]:best=(l,r+1)
            need[stream[l]]+=1
            if need[stream[l]]>0:miss+=1
            l+=1
    return stream[best[0]:best[1]] if best else ''


class Solution:
    def smallestCoveringWindow(self, stream, recipe):
        return _solve(stream, recipe)
