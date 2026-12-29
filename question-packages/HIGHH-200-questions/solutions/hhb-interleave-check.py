"""Reference solution: Two Tapes, One Record
Time: O(n · m)   Space: O(m)
"""
def _solve(first,second,record):
    n,m=len(first),len(second)
    if n+m!=len(record):return False
    f=[False]*(m+1)
    for i in range(n+1):
        for j in range(m+1):
            if i==0 and j==0:f[j]=True;continue
            f[j]=(i>0 and f[j] and first[i-1]==record[i+j-1]) or (j>0 and f[j-1] and second[j-1]==record[i+j-1])
    return f[m]


class Solution:
    def interleaveCheck(self, first, second, record):
        return _solve(first, second, record)
