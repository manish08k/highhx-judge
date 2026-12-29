"""Reference solution: Substrings Showing All Three Signals
Time: O(n)   Space: O(1)
"""
def _solve(signals):
    last={'r':-1,'g':-1,'y':-1};n=0
    for i,c in enumerate(signals):
        last[c]=i;n+=min(last.values())+1
    return n


class Solution:
    def tricolourSubstrings(self, signals):
        return _solve(signals)
