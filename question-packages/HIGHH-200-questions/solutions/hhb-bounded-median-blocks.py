"""Reference solution: Blocks With A High Enough Median
Time: O(n log n)   Space: O(n)
"""
def _solve(grades,m):
    n=len(grades);size=2*n+1;t=[0]*(size+1);p=n+1;total=0
    def add(i):
        while i<=size:t[i]+=1;i+=i&-i
    add(p)
    for g in grades:
        p+=1 if g>=m else -1
        i=p-1
        while i:total+=t[i];i&=i-1
        add(p)
    return total


class Solution:
    def boundedMedianBlocks(self, grades, m):
        return _solve(grades, m)
