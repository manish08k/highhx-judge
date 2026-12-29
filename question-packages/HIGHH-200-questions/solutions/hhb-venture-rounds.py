"""Reference solution: Grow The Capital
Time: O(n log n)   Space: O(n)
"""
def _solve(rounds,capital,ventures):
    import heapq
    s=sorted(ventures);h=[];i=0
    for _ in range(min(rounds,len(s))):
        while i<len(s) and s[i][0]<=capital:heapq.heappush(h,-s[i][1]);i+=1
        if not h:break
        capital-=heapq.heappop(h)
    return capital


class Solution:
    def ventureRounds(self, rounds, capital, ventures):
        return _solve(rounds, capital, ventures)
