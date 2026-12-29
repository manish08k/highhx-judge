"""Reference solution: Split With The Smallest Sum Of Squares
Time: O(groups · n log n)   Space: O(n)
"""
def _solve(loads,groups):
    p=[0]
    for x in loads:p.append(p[-1]+x)
    n=len(loads);prev=[v*v for v in p]
    for g in range(2,groups+1):
        cur=[0]*(n+1);st=[(g,n,g-1,n-1)]
        while st:
            l,r,ol,orr=st.pop()
            if l>r:continue
            m=(l+r)//2;best=1<<62;bj=ol;pm=p[m]
            for j in range(ol,min(orr,m-1)+1):
                d=pm-p[j];v=prev[j]+d*d
                if v<best:best=v;bj=j
            cur[m]=best;st.append((l,m-1,ol,bj));st.append((m+1,r,bj,orr))
        prev=cur
    return prev[n]


class Solution:
    def squareSegmentSplit(self, loads, groups):
        return _solve(loads, groups)
