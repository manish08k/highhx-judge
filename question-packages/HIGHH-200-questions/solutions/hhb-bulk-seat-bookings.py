"""Reference solution: Bulk Seat Bookings
Time: O(n + q)   Space: O(n)
"""
def _solve(n,bookings):
    d=[0]*(n+1)
    for l,r in bookings:d[l]+=1;d[r+1]-=1
    out=[];s=0
    for i in range(n):s+=d[i];out.append(s)
    return out


class Solution:
    def bulkSeatBookings(self, n, bookings):
        return _solve(n, bookings)
