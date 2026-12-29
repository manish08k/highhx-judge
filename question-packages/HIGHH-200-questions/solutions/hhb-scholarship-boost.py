"""Reference solution: Who Can Reach The Top
Time: O(n)   Space: O(n)
"""
def _solve(scores,bonus):
    m=max(scores)
    return [i for i,x in enumerate(scores) if x+bonus>=m]


class Solution:
    def scholarshipBoost(self, scores, bonus):
        return _solve(scores, bonus)
