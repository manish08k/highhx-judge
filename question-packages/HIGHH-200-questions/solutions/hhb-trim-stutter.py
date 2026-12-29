"""Reference solution: Trim The Stutter
Time: O(n)   Space: O(n)
"""
def _solve(text,k):
    out=[];prev='';run=0
    for c in text:
        run=run+1 if c==prev else 1;prev=c
        if run<=k:out.append(c)
    return ''.join(out)


class Solution:
    def trimStutter(self, text, k):
        return _solve(text, k)
