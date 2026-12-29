"""Reference solution: Passphrase Strength Score
Time: O(n)   Space: O(1)
"""
def _solve(phrase):
    return (len(phrase)>=10)+any(c.islower() for c in phrase)+any(c.isupper() for c in phrase)+any(c.isdigit() for c in phrase)+any(not c.isalnum() for c in phrase)


class Solution:
    def passphraseScore(self, phrase):
        return _solve(phrase)
