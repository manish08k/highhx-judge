"""Reference solution: Fewest Pins For The Banners
Time: O(n log n)   Space: O(1)
"""
def _solve(banners):
    last=None;n=0
    for l,r in sorted(banners,key=lambda x:x[1]):
        if last is None or l>last:last=r;n+=1
    return n


class Solution:
    def pinTheBanners(self, banners):
        return _solve(banners)
