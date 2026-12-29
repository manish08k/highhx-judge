"""Reference solution: Split Crates Between Two Trucks
Time: O(n · total)   Space: O(total)
"""
def _solve(crates):
    t=sum(crates);bits=1
    for c in crates:bits|=bits<<c
    s=t//2
    while not bits>>s&1:s-=1
    return t-2*s


class Solution:
    def twoCrews(self, crates):
        return _solve(crates)
