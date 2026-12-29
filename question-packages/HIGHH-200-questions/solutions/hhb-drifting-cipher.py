"""Reference solution: Drifting Shift Cipher
Time: O(n)   Space: O(n)
"""
def _solve(code,key):
    return ''.join(chr((ord(c)-97-key-i)%26+97) for i,c in enumerate(code))


class Solution:
    def driftingCipher(self, code, key):
        return _solve(code, key)
