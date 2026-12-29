"""Reference solution: Towers Visible From The West
Time: O(n)   Space: O(1)
"""
def _solve(heights):
    best=0;n=0
    for h in heights:
        if h>best:best=h;n+=1
    return n


class Solution:
    def skylineGlimpses(self, heights):
        return _solve(heights)
