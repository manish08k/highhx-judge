"""Reference solution: Rebuild The Ticket Queue
Time: O(n²)   Space: O(n)
"""
def _solve(people):
    out=[]
    for h,k in sorted(people,key=lambda p:(-p[0],p[1])):out.insert(k,[h,k])
    return out


class Solution:
    def rebuildQueue(self, people):
        return _solve(people)
