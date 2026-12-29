"""Reference solution: Price Span Before A Higher Day
Time: O(n)   Space: O(n)
"""
def _solve(prices):
    st=[];out=[]
    for i,p in enumerate(prices):
        while st and prices[st[-1]]<=p:st.pop()
        out.append(i-(st[-1] if st else -1));st.append(i)
    return out


class Solution:
    def pendingPriceDrops(self, prices):
        return _solve(prices)
