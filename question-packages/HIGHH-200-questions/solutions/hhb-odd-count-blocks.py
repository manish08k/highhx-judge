"""Reference solution: Blocks With Exactly K Odd Values
Time: O(n)   Space: O(n)
"""
def _solve(nums,k):
    c=[0]*(len(nums)+1);c[0]=1;p=n=0
    for x in nums:
        p+=x&1
        if p>=k:n+=c[p-k]
        c[p]+=1
    return n


class Solution:
    def oddCountBlocks(self, nums, k):
        return _solve(nums, k)
