"""Reference solution: Square Crate Pyramid
Time: O(crates^(1/3))   Space: O(1)
"""
def _solve(crates):
    h=0
    while (h+1)**2<=crates:
        h+=1;crates-=h*h
    return h


class Solution:
    def cratePyramidLayers(self, crates):
        return _solve(crates)
