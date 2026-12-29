"""Reference solution: Count Anagram Families
Time: O(total · log L)   Space: O(total)
"""
def _solve(words):
    return len({''.join(sorted(w)) for w in words})


class Solution:
    def anagramFamilies(self, words):
        return _solve(words)
