"""Reference solution: Shelving Books In Order
Time: O(n)   Space: O(1)
"""
def _solve(widths,shelf):
    n,used=1,0
    for w in widths:
        if used+w>shelf:n+=1;used=0
        used+=w
    return n


class Solution:
    def shelfPackingOrder(self, widths, shelf):
        return _solve(widths, shelf)
