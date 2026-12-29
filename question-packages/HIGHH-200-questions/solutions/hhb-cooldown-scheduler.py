"""Reference solution: Kiln Cooldown Schedule
Time: O(n)   Space: O(1)
"""
def _solve(jobs,gap):
    from collections import Counter
    c=Counter(jobs);f=max(c.values());m=sum(v==f for v in c.values())
    return max(len(jobs),(f-1)*(gap+1)+m)


class Solution:
    def cooldownScheduler(self, jobs, gap):
        return _solve(jobs, gap)
