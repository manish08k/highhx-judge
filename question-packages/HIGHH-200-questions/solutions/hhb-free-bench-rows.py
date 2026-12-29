"""Reference solution: Rows With A Free Bench
Time: O(rows · cols)   Space: O(1)
"""
def _solve(seats,k):
    n=0
    for row in seats:
        run=0
        for x in row:
            run=0 if x else run+1
            if run>=k:n+=1;break
    return n


class Solution:
    def freeBenchRows(self, seats, k):
        return _solve(seats, k)
