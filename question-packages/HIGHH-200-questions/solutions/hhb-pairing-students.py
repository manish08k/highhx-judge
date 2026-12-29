"""Reference solution: Closest Partner Pairing
Time: O(n log n)   Space: O(n)
"""
def _solve(skills):
    a=sorted(skills)
    return sum(a[i+1]-a[i] for i in range(0,len(a),2))


class Solution:
    def pairingStudents(self, skills):
        return _solve(skills)
