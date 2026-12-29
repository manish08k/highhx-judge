"""Reference solution: Longest Passage With Even Vowels
Time: O(n)   Space: O(1)
"""
def _solve(text):
    first={0:-1};m=best=0
    for i,c in enumerate(text):
        k='aeiou'.find(c)
        if k>=0:m^=1<<k
        if m in first:best=max(best,i-first[m])
        else:first[m]=i
    return best


class Solution:
    def evenVowelWindow(self, text):
        return _solve(text)
