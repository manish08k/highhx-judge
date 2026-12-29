"""Reference solution: Most Profitable Non-Clashing Contracts
Time: O(n log n)   Space: O(n)
"""
def _solve(shifts,pay):
    import bisect
    ends=[0];best=[0]
    for (s,e),p in sorted(zip(shifts,pay),key=lambda x:x[0][1]):
        v=max(best[-1],p+best[bisect.bisect_right(ends,s)-1 if bisect.bisect_right(ends,s) else 0])
        ends.append(e);best.append(v)
    return best[-1]


class Solution:
    def contractSelection(self, shifts, pay):
        return _solve(shifts, pay)
