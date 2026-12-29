"""Reference solution: Unfold The Shorthand
Time: O(output length)   Space: O(output length)
"""
def _solve(code):
    st=[];cur='';k=0
    for c in code:
        if c.isdigit():k=k*10+int(c)
        elif c=='[':st.append((cur,k));cur='';k=0
        elif c==']':
            p,n=st.pop();cur=p+cur*n
        else:cur+=c
    return cur


class Solution:
    def unfoldShorthand(self, code):
        return _solve(code)
