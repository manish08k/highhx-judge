"""Reference solution: Highest Score With Limited Hops
Time: O(n)   Space: O(n)
"""
def _solve(tiles,reach):
    from collections import deque
    best=[tiles[0]]+[0]*(len(tiles)-1);q=deque([0])
    for i in range(1,len(tiles)):
        if q[0]<i-reach:q.popleft()
        best[i]=tiles[i]+best[q[0]]
        while q and best[q[-1]]<=best[i]:q.pop()
        q.append(i)
    return best[-1]


class Solution:
    def windowedHops(self, tiles, reach):
        return _solve(tiles, reach)
