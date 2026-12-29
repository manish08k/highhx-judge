"""Reference solution: Spread Out The Beacons
Time: O(n log n + n log R)   Space: O(n)
"""
def _solve(posts,beacons):
    p=sorted(posts);lo,hi=1,p[-1]-p[0]
    while lo<hi:
        m=(lo+hi+1)//2;c=1;last=p[0]
        for x in p:
            if x-last>=m:c+=1;last=x
        if c>=beacons:lo=m
        else:hi=m-1
    return lo


class Solution:
    def beaconSpacing(self, posts, beacons):
        return _solve(posts, beacons)
