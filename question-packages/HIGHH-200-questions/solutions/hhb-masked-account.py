"""Reference solution: Mask The Account Code
Time: O(n)   Space: O(n)
"""
def _solve(code):
    hide=sum(c.isalnum() for c in code)-4;out=[]
    for c in code:
        if c.isalnum() and hide>0:out.append('*');hide-=1
        else:out.append(c)
    return ''.join(out)


class Solution:
    def maskedAccount(self, code):
        return _solve(code)
