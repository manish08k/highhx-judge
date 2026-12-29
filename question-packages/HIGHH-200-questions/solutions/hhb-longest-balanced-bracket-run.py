"""Reference solution: Longest Well-Formed Bracket Run
Time: O(n)   Space: O(n)
"""
def _solve(tape):
    st=[-1];best=0
    for i,c in enumerate(tape):
        if c=='(':st.append(i)
        else:
            st.pop()
            if st:best=max(best,i-st[-1])
            else:st.append(i)
    return best


class Solution:
    def longestBalancedBracketRun(self, tape):
        return _solve(tape)
