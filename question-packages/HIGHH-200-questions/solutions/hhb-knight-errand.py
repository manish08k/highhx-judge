"""Reference solution: Knight Errand On A Board
Time: O(n²)   Space: O(n²)
"""
def _solve(n,start,goal):
    d={start:0};q=[start]
    for s in q:
        r,c=divmod(s,n)
        for dr,dc in ((1,2),(2,1),(-1,2),(-2,1),(1,-2),(2,-1),(-1,-2),(-2,-1)):
            x,y=r+dr,c+dc
            if 0<=x<n and 0<=y<n and x*n+y not in d:d[x*n+y]=d[s]+1;q.append(x*n+y)
    return d.get(goal,-1)


class Solution:
    def knightErrand(self, n, start, goal):
        return _solve(n, start, goal)
