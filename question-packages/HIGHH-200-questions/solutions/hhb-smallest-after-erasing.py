"""Reference solution: Smallest Number After Erasing Digits
Time: O(n)   Space: O(n)
"""
def _solve(number,k):
    st=[]
    for d in number:
        while k and st and st[-1]>d:st.pop();k-=1
        st.append(d)
    if k:del st[-k:]
    return ''.join(st).lstrip('0') or '0'


class Solution:
    def smallestAfterErasing(self, number, k):
        return _solve(number, k)
