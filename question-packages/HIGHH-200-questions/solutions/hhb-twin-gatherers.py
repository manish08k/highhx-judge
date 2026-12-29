"""Reference solution: Two Robots Gathering Berries
Time: O(rows · cols² · 9)   Space: O(cols²)
"""
def _solve(patch):
    C=len(patch[0]);N=-10**9
    f={(0,C-1):patch[0][0]+patch[0][C-1]}
    for row in patch[1:]:
        g={}
        for (a,b),v in f.items():
            for x in (a-1,a,a+1):
                if 0<=x<C:
                    for y in (b-1,b,b+1):
                        if 0<=y<C:
                            s=v+row[x]+(row[y] if x!=y else 0)
                            if s>g.get((x,y),N):g[(x,y)]=s
        f=g
    return max(f.values())


class Solution:
    def twinGatherers(self, patch):
        return _solve(patch)
