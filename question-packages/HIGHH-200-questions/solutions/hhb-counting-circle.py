"""Reference solution: Last Player In The Counting Circle
Time: O(n)   Space: O(1)
"""
def _solve(players,step):
    j=0
    for k in range(2,players+1):j=(j+step)%k
    return j+1


class Solution:
    def countingCircle(self, players, step):
        return _solve(players, step)
