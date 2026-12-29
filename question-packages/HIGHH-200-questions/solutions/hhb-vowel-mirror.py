"""Reference solution: Mirror The Vowels
Time: O(n)   Space: O(n)
"""
def _solve(text):
    v=[c for c in text if c.lower() in 'aeiou']
    return ''.join(v.pop() if c.lower() in 'aeiou' else c for c in text)


class Solution:
    def vowelMirror(self, text):
        return _solve(text)
