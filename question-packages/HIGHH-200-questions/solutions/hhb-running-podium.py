"""Reference solution: Live Podium Cutoff
Time: O(n log k)   Space: O(k)
"""
def _solve(scores,k):
    import heapq
    h=[];out=[]
    for x in scores:
        heapq.heappush(h,x)
        if len(h)>k:heapq.heappop(h)
        out.append(h[0] if len(h)==k else -1)
    return out


class Solution:
    def runningPodium(self, scores, k):
        return _solve(scores, k)
