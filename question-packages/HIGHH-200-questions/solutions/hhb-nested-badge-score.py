"""Reference solution: Score Of Nested Badges
Time: O(n)   Space: O(1)
"""
def _solve(shape):
    d=t=0;p=''
    for c in shape:
        if c=='(':d+=1
        else:
            d-=1
            if p=='(':t+=1<<d
        p=c
    return t


class Solution:
    def nestedBadgeScore(self, shape):
        return _solve(shape)
