"""Reference solution: Canonical Folder Path
Time: O(n)   Space: O(n)
"""
def _solve(path):
    st=[]
    for seg in path.split('/'):
        if seg=='..':
            if st:st.pop()
        elif seg not in ('','.'):st.append(seg)
    return '/'+'/'.join(st)


class Solution:
    def canonicalDirectory(self, path):
        return _solve(path)
