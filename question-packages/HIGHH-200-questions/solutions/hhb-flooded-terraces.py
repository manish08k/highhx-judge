"""Reference solution: Water Held By The Terraces
Time: O(rc log(rc))   Space: O(rc)
"""
def _solve(terrain):
    import heapq
    R,C=len(terrain),len(terrain[0]);seen=[[False]*C for _ in range(R)];h=[]
    for i in range(R):
        for j in range(C):
            if i in (0,R-1) or j in (0,C-1):seen[i][j]=True;h.append((terrain[i][j],i,j))
    heapq.heapify(h);total=0
    while h:
        lv,i,j=heapq.heappop(h)
        for x,y in ((i+1,j),(i-1,j),(i,j+1),(i,j-1)):
            if 0<=x<R and 0<=y<C and not seen[x][y]:
                seen[x][y]=True;v=terrain[x][y]
                if v<lv:total+=lv-v;v=lv
                heapq.heappush(h,(v,x,y))
    return total


class Solution:
    def floodedTerraces(self, terrain):
        return _solve(terrain)
