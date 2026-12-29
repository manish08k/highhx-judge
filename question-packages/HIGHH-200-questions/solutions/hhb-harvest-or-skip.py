"""Reference solution: Claim A Value, Lose Its Neighbours
Time: O(n + max)   Space: O(max)
"""
def _solve(tokens):
    w=[0]*(max(tokens)+1)
    for t in tokens:w[t]+=t
    a=b=0
    for x in w:a,b=b,max(b,a+x)
    return b


class Solution:
    def harvestOrSkip(self, tokens):
        return _solve(tokens)
