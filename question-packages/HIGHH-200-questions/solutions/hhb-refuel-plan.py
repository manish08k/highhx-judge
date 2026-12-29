"""Reference solution: Fewest Refuelling Stops
Time: O(n log n)   Space: O(n)
"""
def _solve(target,fuel,stations):
    import heapq
    h=[];reach=fuel;n=0
    for pos,l in sorted(stations)+[[target,0]]:
        if pos>target:break
        while reach<pos:
            if not h:return -1
            reach-=heapq.heappop(h);n+=1
        heapq.heappush(h,-l)
    return n


class Solution:
    def refuelPlan(self, target, fuel, stations):
        return _solve(target, fuel, stations)
