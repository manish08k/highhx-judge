"""Reference solution: Letters In Both Cases
Time: O(n)   Space: O(1)
"""
def _solve(text):
    s=set(text)
    return sum(c in s and c.upper() in s for c in 'abcdefghijklmnopqrstuvwxyz')


class Solution:
    def bothCases(self, text):
        return _solve(text)
