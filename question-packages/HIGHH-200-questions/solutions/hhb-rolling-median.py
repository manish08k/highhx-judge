"""Reference solution: Rolling Median Of Sensor Readings
Time: O(n log w) with two heaps   Space: O(w)
"""
def _solve(readings,width):
    import bisect
    s=sorted(readings[:width]);out=[]
    i=width
    while True:
        out.append(s[(width-1)//2]+s[width//2])
        if i==len(readings):return out
        del s[bisect.bisect_left(s,readings[i-width])]
        bisect.insort(s,readings[i]);i+=1


class Solution:
    def rollingMedian(self, readings, width):
        return _solve(readings, width)
