"""Reference solution: Ledger With Undo
Time: O(n)   Space: O(n)
"""
def _solve(ops):
    st=[]
    for x in ops:
        if x>0:st.append(x)
        elif x==0:
            if st:st.pop()
        elif x==-1:
            if st:st.append(st[-1])
        elif len(st)>=2:st.append(st[-1]+st[-2])
    return sum(st)


class Solution:
    def undoLedger(self, ops):
        return _solve(ops)
