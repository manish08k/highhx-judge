"""Reference solution: Dense Rank Labels
Time: O(n log n)   Space: O(n)
"""
def _solve(marks):
    r={v:i+1 for i,v in enumerate(sorted(set(marks)))}
    return [r[v] for v in marks]


class Solution:
    def denseRanking(self, marks):
        return _solve(marks)
