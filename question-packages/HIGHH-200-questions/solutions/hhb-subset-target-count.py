"""Reference solution: Ingredient Sets With An Exact Weight
Time: O(n · target)   Space: O(target)
"""
def _solve(weights,target):
    f=[1]+[0]*target
    for w in weights:
        for s in range(target,w-1,-1):f[s]+=f[s-w]
    return f[target]


class Solution:
    def subsetTargetCount(self, weights, target):
        return _solve(weights, target)
