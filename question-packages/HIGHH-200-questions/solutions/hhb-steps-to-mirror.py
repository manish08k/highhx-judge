"""Reference solution: Reverse And Add Until Palindrome
Time: O(20 · digits)   Space: O(digits)
"""
def _solve(n):
    for i in range(21):
        s=str(n)
        if s==s[::-1]:return i
        n+=int(s[::-1])
    return -1


class Solution:
    def stepsToMirror(self, n):
        return _solve(n)
