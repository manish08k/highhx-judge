"""Reference solution: Longest Tied Stretch
Time: O(n)   Space: O(n)
"""
def _solve(votes):
    first={0:-1};s=best=0
    for i,v in enumerate(votes):
        s+=1 if v else -1
        if s in first:best=max(best,i-first[s])
        else:first[s]=i
    return best


class Solution:
    def evenSplitVotes(self, votes):
        return _solve(votes)
