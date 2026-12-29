"""Reference solution: Scrambled Badge Sightings
Time: O(n · alphabet)   Space: O(alphabet)
"""
def _solve(log,badge):
    from collections import Counter
    m=len(badge);need=Counter(badge);w=Counter();out=[]
    for i,c in enumerate(log):
        w[c]+=1
        if i>=m:w[log[i-m]]-=1
        if i>=m-1 and all(w[x]==need[x] for x in 'abcdefghijklmnopqrstuvwxyz'):out.append(i-m+1)
    return out


class Solution:
    def scrambledBadgeHits(self, log, badge):
        return _solve(log, badge)
