"""Reference solution: Double Every Blank Slot
Time: O(n)   Space: O(n)
"""
def _solve(slots):
    out=[]
    for x in slots:
        out.append(x)
        if x==0:out.append(0)
        if len(out)>=len(slots):break
    return out[:len(slots)]


class Solution:
    def doubleTheBlanks(self, slots):
        return _solve(slots)
