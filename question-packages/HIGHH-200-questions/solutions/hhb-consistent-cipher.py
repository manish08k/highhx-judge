"""Reference solution: Consistent Substitution
Time: O(n)   Space: O(1)
"""
def _solve(plain,coded):
    return len(plain)==len(coded) and len(set(zip(plain,coded)))==len(set(plain))==len(set(coded))


class Solution:
    def consistentCipher(self, plain, coded):
        return _solve(plain, coded)
