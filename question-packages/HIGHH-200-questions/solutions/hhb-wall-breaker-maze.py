"""Reference solution: Maze With A Limited Drill
Time: O(rc · drill)   Space: O(rc)
"""
def _solve(maze,drill):
    R,C=len(maze),len(maze[0]);best=[[-1]*C for _ in range(R)];best[0][0]=drill
    front=[(0,0,drill)];d=0
    while front:
        nxt=[]
        for i,j,k in front:
            if i==R-1 and j==C-1:return d
            for x,y in ((i+1,j),(i-1,j),(i,j+1),(i,j-1)):
                if 0<=x<R and 0<=y<C:
                    left=k-maze[x][y]
                    if left>best[x][y]:best[x][y]=left;nxt.append((x,y,left))
        front=nxt;d+=1
    return -1


class Solution:
    def wallBreakerMaze(self, maze, drill):
        return _solve(maze, drill)
