"""Reference solution: Deepest Stack Of Nesting Crates
Time: O(n log n)   Space: O(n)
"""
def _solve(crates):
    import bisect
    t=[]
    for w,h in sorted(crates,key=lambda c:(c[0],-c[1])):
        i=bisect.bisect_left(t,h)
        t[i:i+1]=[h]
    return len(t)


class Solution:
    def nestingCrates(self, crates):
        return _solve(crates)
