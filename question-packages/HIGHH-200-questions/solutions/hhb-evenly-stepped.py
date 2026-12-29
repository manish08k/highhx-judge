"""Reference solution: Longest Evenly Stepped Subsequence
Time: O(n²)   Space: O(n²)
"""
def _solve(marks):
    dp=[{} for _ in marks];best=1
    for i,x in enumerate(marks):
        di=dp[i]
        for j in range(i):
            d=x-marks[j];v=dp[j].get(d,1)+1;di[d]=v
            if v>best:best=v
    return best


class Solution:
    def evenlyStepped(self, marks):
        return _solve(marks)
