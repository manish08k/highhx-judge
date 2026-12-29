"""Reference solution: Count Later Smaller Values
Time: O(n log n)   Space: O(n)
"""
def _solve(queue):
    r={v:i+1 for i,v in enumerate(sorted(set(queue)))};m=len(r);t=[0]*(m+1);out=[]
    for x in reversed(queue):
        i=r[x]-1;s=0
        while i:s+=t[i];i&=i-1
        out.append(s);i=r[x]
        while i<=m:t[i]+=1;i+=i&-i
    return out[::-1]


class Solution:
    def laterAndSmaller(self, queue):
        return _solve(queue)
