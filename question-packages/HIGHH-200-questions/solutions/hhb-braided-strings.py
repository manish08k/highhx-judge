"""Reference solution: Braided Strings
Time: O(n + m)   Space: O(n + m)
"""
def _solve(a,b):
    out=[]
    for i in range(max(len(a),len(b))):
        out.append(a[i:i+1]);out.append(b[i:i+1])
    return ''.join(out)


class Solution:
    def braidedStrings(self, a, b):
        return _solve(a, b)
