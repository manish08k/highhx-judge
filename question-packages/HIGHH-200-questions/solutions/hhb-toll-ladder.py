"""Reference solution: Fewest Hops Along The Ladder
Time: O(n)   Space: O(1)
"""
def _solve(reach):
    n=len(reach);jumps=end=far=0
    for i in range(n-1):
        far=max(far,i+reach[i])
        if i==end:
            if far<=i:return -1
            jumps+=1;end=far
            if end>=n-1:break
    return jumps


class Solution:
    def tollLadder(self, reach):
        return _solve(reach)
