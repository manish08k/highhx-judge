"""Reference solution: Tickets Built From Three Factors
Time: O(n)   Space: O(n)
"""
def _solve(n):
    a=[1];i=j=k=0
    while len(a)<n:
        x=min(2*a[i],3*a[j],5*a[k]);a.append(x)
        if x==2*a[i]:i+=1
        if x==3*a[j]:j+=1
        if x==5*a[k]:k+=1
    return a[-1]


class Solution:
    def uglyTickets(self, n):
        return _solve(n)
