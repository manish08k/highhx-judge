"""Reference solution: Head-On Courier Drones
Time: O(n)   Space: O(n)
"""
def _solve(drones):
    st=[]
    for d in drones:
        alive=True
        while alive and d<0 and st and st[-1]>0:
            if st[-1]<-d:st.pop()
            elif st[-1]==-d:st.pop();alive=False
            else:alive=False
        if alive:st.append(d)
    return st


class Solution:
    def droneCollisions(self, drones):
        return _solve(drones)
