"""Reference solution: Blocks Whose Total Lands In A Band
Time: O(n log n)   Space: O(n)
"""
def _solve(flows,low,high):
    import bisect
    p=[0]
    for x in flows:p.append(p[-1]+x)
    vals=sorted(set(p));m=len(vals);t=[0]*(m+1);total=0
    def q(i):
        s=0
        while i:s+=t[i];i&=i-1
        return s
    for v in p:
        total+=q(bisect.bisect_right(vals,v-low))-q(bisect.bisect_left(vals,v-high))
        i=bisect.bisect_left(vals,v)+1
        while i<=m:t[i]+=1;i+=i&-i
    return total


class Solution:
    def segmentBandCount(self, flows, low, high):
        return _solve(flows, low, high)
