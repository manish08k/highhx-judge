"""Reference solution: Friendly Seating Permutations
Time: O(n · 2^n)   Space: O(2^n)
"""
def _solve(n,offset):
    ok=[[b for b in range(n) if (b+1+offset)%i==0 or i%(b+1+offset)==0] for i in range(1,n+1)]
    f=[0]*(1<<n);f[0]=1
    for m in range(1<<n):
        if f[m]:
            seat=bin(m).count('1')
            if seat<n:
                for b in ok[seat]:
                    if not m>>b&1:f[m|1<<b]+=f[m]
    return f[-1]


class Solution:
    def divisibleNeighbourOrders(self, n, offset):
        return _solve(n, offset)
