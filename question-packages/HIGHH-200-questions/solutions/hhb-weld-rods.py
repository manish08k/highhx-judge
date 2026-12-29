"""Reference solution: Cheapest Way To Weld Rods
Time: O(n log n)   Space: O(n)
"""
def _solve(rods):
    import heapq
    h=list(rods);heapq.heapify(h);t=0
    while len(h)>1:
        s=heapq.heappop(h)+heapq.heappop(h);t+=s;heapq.heappush(h,s)
    return t


class Solution:
    def weldRods(self, rods):
        return _solve(rods)
