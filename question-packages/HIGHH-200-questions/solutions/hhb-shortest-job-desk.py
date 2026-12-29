"""Reference solution: Help Desk Shortest Job Order
Time: O(n log n)   Space: O(n)
"""
def _solve(tickets):
    import heapq
    order=sorted(range(len(tickets)),key=lambda i:tickets[i][0]);h=[];out=[];t=0;p=0
    while len(out)<len(tickets):
        if not h and t<tickets[order[p]][0]:t=tickets[order[p]][0]
        while p<len(order) and tickets[order[p]][0]<=t:
            i=order[p];heapq.heappush(h,(tickets[i][1],i));p+=1
        e,i=heapq.heappop(h);t+=e;out.append(i)
    return out


class Solution:
    def shortestJobDesk(self, tickets):
        return _solve(tickets)
