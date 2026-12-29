"""Reference solution: Fewest Rafts For The Crew
Time: O(n log n)   Space: O(n)
"""
def _solve(weights,limit):
    w=sorted(weights);i,j=0,len(w)-1;n=0
    while i<=j:
        if i<j and w[i]+w[j]<=limit:i+=1
        j-=1;n+=1
    return n


class Solution:
    def raftLoading(self, weights, limit):
        return _solve(weights, limit)
