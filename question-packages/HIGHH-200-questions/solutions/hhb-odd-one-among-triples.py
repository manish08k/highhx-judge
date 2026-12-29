"""Reference solution: The Value Seen Only Once In Triples
Time: O(n)   Space: O(1)
"""
def _solve(readings):
    ones=twos=0
    for x in readings:
        ones=(ones^x)&~twos;twos=(twos^x)&~ones
    return ones


class Solution:
    def oddOneAmongTriples(self, readings):
        return _solve(readings)
