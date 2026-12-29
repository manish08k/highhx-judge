"""Reference solution: Robot In A Walled Yard
Time: O(n)   Space: O(1)
"""
def _solve(width,height,moves):
    x=y=0
    for c in moves:
        if c=='R':x=min(width-1,x+1)
        elif c=='L':x=max(0,x-1)
        elif c=='U':y=min(height-1,y+1)
        else:y=max(0,y-1)
    return [x,y]


class Solution:
    def walledRobot(self, width, height, moves):
        return _solve(width, height, moves)
