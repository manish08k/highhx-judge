"""Reference solution: Largest Number From Fragments
Time: O(n log n · L)   Space: O(n · L)
"""
def _solve(fragments):
    from functools import cmp_to_key
    s=sorted(map(str,fragments),key=cmp_to_key(lambda a,b:-1 if a+b>b+a else (1 if a+b<b+a else 0)))
    return ''.join(s).lstrip('0') or '0'


class Solution:
    def largestJoin(self, fragments):
        return _solve(fragments)
