"""Reference solution: Most Requested Songs
Time: O(n + d log d)   Space: O(d)
"""
def _solve(requests,k):
    from collections import Counter
    c=Counter(requests)
    return sorted(c,key=lambda w:(-c[w],w))[:k]


class Solution:
    def mostRequestedSongs(self, requests, k):
        return _solve(requests, k)
