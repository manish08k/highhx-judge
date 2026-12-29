"""Reference solution: Balanced Playlist Parts
Time: O(n log S)   Space: O(1)
"""
def _solve(tracks,parts):
    lo,hi=max(tracks),sum(tracks)
    while lo<hi:
        m=(lo+hi)//2;k=1;s=0
        for t in tracks:
            if s+t>m:k+=1;s=0
            s+=t
        if k<=parts:hi=m
        else:lo=m+1
    return lo


class Solution:
    def playlistSplit(self, tracks, parts):
        return _solve(tracks, parts)
