"""Reference solution: First Overdraft
Time: O(n)   Space: O(1)
"""
def _solve(opening,moves):
    for i,m in enumerate(moves):
        opening+=m
        if opening<0:return i
    return -1


class Solution:
    def firstOverdraft(self, opening, moves):
        return _solve(opening, moves)
