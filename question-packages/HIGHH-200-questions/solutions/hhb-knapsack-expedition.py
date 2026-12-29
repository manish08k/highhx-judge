"""Reference solution: Pack The Expedition Bag
Time: O(n · capacity)   Space: O(capacity)
"""
def _solve(items,capacity):
    best=[0]*(capacity+1)
    for w,v in items:
        for c in range(capacity,w-1,-1):
            x=best[c-w]+v
            if x>best[c]:best[c]=x
    return best[capacity]


class Solution:
    def knapsackExpedition(self, items, capacity):
        return _solve(items, capacity)
