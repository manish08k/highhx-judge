"""Reference solution: Replay A Least-Recently-Used Cache
Time: O(n)   Space: O(capacity)
"""
def _solve(capacity,requests):
    from collections import OrderedDict
    c=OrderedDict();hits=0
    for x in requests:
        if x in c:hits+=1;c.move_to_end(x)
        else:
            c[x]=1
            if len(c)>capacity:c.popitem(last=False)
    return hits


class Solution:
    def recentCache(self, capacity, requests):
        return _solve(capacity, requests)
