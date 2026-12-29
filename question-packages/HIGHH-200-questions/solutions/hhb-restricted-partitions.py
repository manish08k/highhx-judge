"""Reference solution: Change Lengths Into Plank Orders
Time: O(total)   Space: O(total)
"""
MOD = 1000000007

def _solve(total,largest):
    f=[1]+[0]*total;w=1
    for i in range(1,total+1):
        f[i]=w%MOD;w+=f[i]
        if i>=largest:w-=f[i-largest]
    return f[total]


class Solution:
    def restrictedPartitions(self, total, largest):
        return _solve(total, largest)
