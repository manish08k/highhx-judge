"""Reference solution: Ferry Ticket Line
Time: O(n)   Space: O(1)
"""
def _solve(tickets,k):
    t=tickets[k]
    return sum(min(x,t if i<=k else t-1) for i,x in enumerate(tickets))


class Solution:
    def ferryTicketLine(self, tickets, k):
        return _solve(tickets, k)
