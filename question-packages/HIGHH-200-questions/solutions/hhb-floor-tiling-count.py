"""Reference solution: Tiles For A Floor
Time: O(1)   Space: O(1)
"""
def _solve(length,width,tile):
    return ((length+tile-1)//tile)*((width+tile-1)//tile)


class Solution:
    def floorTilingCount(self, length, width, tile):
        return _solve(length, width, tile)
