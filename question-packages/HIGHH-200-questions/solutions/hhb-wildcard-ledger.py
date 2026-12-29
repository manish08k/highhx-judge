"""Reference solution: Pattern With Star And Dot
Time: O(|text| · |pattern|)   Space: O(|text| · |pattern|)
"""
def _solve(text,pattern):
    n,m=len(text),len(pattern)
    nxt={}
    d=[[False]*(m+1) for _ in range(n+1)];d[n][m]=True
    for i in range(n,-1,-1):
        for j in range(m-1,-1,-1):
            f=i<n and pattern[j] in (text[i],'.')
            if j+1<m and pattern[j+1]=='*':d[i][j]=d[i][j+2] or (f and d[i+1][j])
            else:d[i][j]=f and d[i+1][j+1]
    return d[0][0]


class Solution:
    def wildcardLedger(self, text, pattern):
        return _solve(text, pattern)
