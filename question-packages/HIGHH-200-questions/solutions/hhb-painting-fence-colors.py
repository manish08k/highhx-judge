"""Reference solution: Cheapest Row Of Painted Huts
Time: O(huts · colours)   Space: O(colours)
"""
def _solve(costs):
    k=len(costs[0])
    if k==1:return costs[0][0] if len(costs)==1 else -1
    prev=costs[0]
    for row in costs[1:]:
        i=min(range(k),key=prev.__getitem__);m1=prev[i];m2=min(prev[:i]+prev[i+1:])
        prev=[v+(m2 if c==i else m1) for c,v in enumerate(row)]
    return min(prev)


class Solution:
    def paintingFenceColors(self, costs):
        return _solve(costs)
