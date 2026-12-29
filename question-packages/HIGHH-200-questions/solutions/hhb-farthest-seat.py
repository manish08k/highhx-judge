"""Reference solution: Quietest Seat In The Row
Time: O(n)   Space: O(1)
"""
def _solve(row):
    last=None;best=0
    for i,x in enumerate(row):
        if x:
            best=max(best,i if last is None else (i-last)//2);last=i
    return max(best,len(row)-1-last)


class Solution:
    def farthestSeat(self, row):
        return _solve(row)
