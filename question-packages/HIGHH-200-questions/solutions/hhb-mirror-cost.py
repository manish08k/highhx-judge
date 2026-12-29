"""Reference solution: Cost To Make A Mirror Sequence
Time: O(n)   Space: O(1)
"""
def _solve(nums):
    n=len(nums)
    return sum(abs(nums[i]-nums[n-1-i]) for i in range(n//2))


class Solution:
    def mirrorCost(self, nums):
        return _solve(nums)
