"""Reference solution: Cut Into Self-Contained Chapters
Time: O(n)   Space: O(1)
"""
def _solve(story):
    last={c:i for i,c in enumerate(story)};out=[];start=end=0
    for i,c in enumerate(story):
        end=max(end,last[c])
        if i==end:out.append(i-start+1);start=i+1
    return out


class Solution:
    def chapterCuts(self, story):
        return _solve(story)
