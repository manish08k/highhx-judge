"""Reference solution: Total Of All Window Floors
Time: O(n)   Space: O(n)
"""
MOD = 1000000007

def _solve(levels):
    st=[];total=0;n=len(levels)
    for i in range(n+1):
        cur=levels[i] if i<n else 0
        while st and levels[st[-1]]>=cur:
            j=st.pop();l=st[-1] if st else -1
            total+=levels[j]*(j-l)*(i-j)
        st.append(i)
    return total%MOD


class Solution:
    def subarrayFloorTotal(self, levels):
        return _solve(levels)
