"""Reference solution: Shortest Block Reaching A Goal With Losses
Time: O(n)   Space: O(n)
"""
def _solve(deltas,goal):
    from collections import deque
    p=[0]
    for x in deltas:p.append(p[-1]+x)
    q=deque();best=10**9
    for j,v in enumerate(p):
        while q and v-p[q[0]]>=goal:best=min(best,j-q.popleft())
        while q and p[q[-1]]>=v:q.pop()
        q.append(j)
    return best if best<10**9 else -1


class Solution:
    def signedTargetSpan(self, deltas, goal):
        return _solve(deltas, goal)
