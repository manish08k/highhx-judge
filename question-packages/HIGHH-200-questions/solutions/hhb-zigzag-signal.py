"""Reference solution: Zigzag Signal Check
Time: O(n)   Space: O(1)
"""
def _solve(signal):
    prev=0
    for x,y in zip(signal,signal[1:]):
        d=(y>x)-(y<x)
        if d==0 or d==prev:return False
        prev=d
    return True


class Solution:
    def zigzagSignal(self, signal):
        return _solve(signal)
