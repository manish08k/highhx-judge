"""Reference solution: Shuttle Peak Load
Time: O(n)   Space: O(1)
"""
def _solve(stops):
    load=best=0
    for off,on in stops:
        load=max(0,load-off)+on;best=max(best,load)
    return best


class Solution:
    def shuttlePeakLoad(self, stops):
        return _solve(stops)
