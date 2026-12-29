"""Reference solution: Tower Height After Each Block
Time: O(n²), or O(n log n) with a segment tree   Space: O(n)
"""
def _solve(blocks):
    placed=[];best=0;out=[]
    for l,s in blocks:
        r=l+s;base=0
        for a,b,h in placed:
            if h>base and a<r and l<b:base=h
        top=base+s;placed.append((l,r,top))
        if top>best:best=top
        out.append(best)
    return out


class Solution:
    def fallingBlocksHeight(self, blocks):
        return _solve(blocks)
