"""Reference solution: Headline Casing
Time: O(total length)   Space: O(total length)
"""
def _solve(words):
    return [w.lower() if len(w)<3 else w[0].upper()+w[1:].lower() for w in words]


class Solution:
    def headlineCasing(self, words):
        return _solve(words)
