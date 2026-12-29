"""Reference solution: Smallest Window Containing In Order
Time: O(n · m)   Space: O(m)
"""
def _solve(signal,motif):
    m=len(motif);st=[-1]*(m+1);best=None
    pos={}
    for j,c in enumerate(motif):pos.setdefault(c,[]).append(j)
    for i,c in enumerate(signal):
        for j in reversed(pos.get(c,())):
            v=i if j==0 else st[j]
            if v>=0:
                st[j+1]=v
                if j==m-1 and (best is None or i-v+1<best[1]-best[0]):best=(v,i+1)
    return signal[best[0]:best[1]] if best else ''


class Solution:
    def orderedWindowCover(self, signal, motif):
        return _solve(signal, motif)
