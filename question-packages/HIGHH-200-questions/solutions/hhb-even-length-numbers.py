"""Reference solution: Numbers With Even Digit Count
Time: O(n)   Space: O(1)
"""
def _solve(nums):
    return sum(len(str(x))%2==0 for x in nums)


class Solution:
    def evenLengthNumbers(self, nums):
        return _solve(nums)
