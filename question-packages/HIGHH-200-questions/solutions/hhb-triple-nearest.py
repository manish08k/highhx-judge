"""Reference solution: Three Weights Closest To Target
Time: O(n²)   Space: O(n)
"""
def _solve(weights,target):
    a=sorted(weights);n=len(a);best=(10**9,0)
    for i in range(n-2):
        j,k=i+1,n-1;t=target-a[i]
        while j<k:
            s=a[j]+a[k]
            d=abs(s-t)
            if d<best[0] or (d==best[0] and s+a[i]<best[1]):best=(d,s+a[i])
            if s<t:j+=1
            elif s>t:k-=1
            else:return target
    return best[1]


class Solution:
    def tripleNearest(self, weights, target):
        return _solve(weights, target)
