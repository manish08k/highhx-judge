"""Reference solution: The Busiest Study Room
Time: O(s log s + s log r)   Space: O(s + r)
"""
def _solve(rooms,sessions):
    import heapq
    free=list(range(rooms));busy=[];c=[0]*rooms
    for s,e in sorted(sessions):
        while busy and busy[0][0]<=s:heapq.heappush(free,heapq.heappop(busy)[1])
        if free:r=heapq.heappop(free);heapq.heappush(busy,(e,r))
        else:
            t,r=heapq.heappop(busy);heapq.heappush(busy,(t+e-s,r))
        c[r]+=1
    return c.index(max(c))


class Solution:
    def busiestMeetingRoom(self, rooms, sessions):
        return _solve(rooms, sessions)
