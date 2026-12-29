"""Reference solution: Back And Forth Baton
Time: O(1)   Space: O(1)
"""
def _solve(runners,seconds):
    p=2*(runners-1);t=seconds%p
    return 1+min(t,p-t)


class Solution:
    def relayBaton(self, runners, seconds):
        return _solve(runners, seconds)
