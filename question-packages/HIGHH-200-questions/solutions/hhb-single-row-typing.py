"""Reference solution: One Row Keyboard Timing
Time: O(n)   Space: O(1)
"""
def _solve(layout,word):
    pos={c:i for i,c in enumerate(layout)};cur=t=0
    for c in word:
        t+=abs(pos[c]-cur);cur=pos[c]
    return t


class Solution:
    def singleRowTyping(self, layout, word):
        return _solve(layout, word)
