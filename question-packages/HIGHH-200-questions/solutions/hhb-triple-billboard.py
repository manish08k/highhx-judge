"""Reference solution: Three Non-Overlapping Ad Windows
Time: O(n)   Space: O(n)
"""
def _solve(views,width):
    s=[sum(views[:width])]
    for i in range(width,len(views)):s.append(s[-1]+views[i]-views[i-width])
    n=len(s);L=[0]*n;R=[n-1]*n
    for i in range(1,n):L[i]=i if s[i]>s[L[i-1]] else L[i-1]
    for i in range(n-2,-1,-1):R[i]=i if s[i]>=s[R[i+1]] else R[i+1]
    best=-1;ans=None
    for m in range(width,n-width):
        l,r=L[m-width],R[m+width];v=s[l]+s[m]+s[r]
        if v>best:best=v;ans=[l,m,r]
    return ans


class Solution:
    def tripleBillboard(self, views, width):
        return _solve(views, width)
