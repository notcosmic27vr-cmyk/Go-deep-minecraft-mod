# can a player walk (jumping one block, falling any height) from the hub to every room, and back up?
import pickle,json,numpy as np
from collections import deque
W,pal=pickle.load(open('w.pkl','rb')); R=126
sol=np.array([p.startswith('minecraft:') and p!='minecraft:air' and ':light' not in p for p in pal])[W]; J={l.split('|')[0]:l.split('|') for l in open('/home/claude/b/jar/godeep_blocks.txt')}
full=np.zeros(len(pal),bool)
for i,p in enumerate(pal):
    if p.startswith('yeepmod:') and '_chunk' in p: full[i]=True
sol|=full[W]; H=W.shape[0]; free=~sol[:-1]&~sol[1:]; free=np.concatenate([free,free[-1:]]); stand=free.copy(); stand[1:]&=sol[:-1]
def flood(start,back):
    seen=np.zeros_like(stand); q=deque([start]); seen[start]=1
    while q:
        y,z,x=q.popleft()
        for dz,dx in((0,1),(0,-1),(1,0),(-1,0)):
            Z,X=z+dz,x+dx
            if not(0<=Z<2*R and 0<=X<2*R): continue
            if back:                                # places from which you can get here: one below, level, or anywhere above
                for Y in (y-1,y):
                    if stand[Y,Z,X] and not seen[Y,Z,X] and (Y==y or free[Y+1,Z,X]): seen[Y,Z,X]=1; q.append((Y,Z,X))
                for Y in range(y+1,min(y+20,H-1)):
                    if not free[Y,z,x]: break
                    if stand[Y,Z,X] and not seen[Y,Z,X]: seen[Y,Z,X]=1; q.append((Y,Z,X))
            else:
                Y=y+1
                if stand[Y,Z,X] and free[Y,z,x]:
                    if not seen[Y,Z,X]: seen[Y,Z,X]=1; q.append((Y,Z,X))
                    continue
                Y=y
                while Y>1 and free[Y,Z,X] and not stand[Y,Z,X]: Y-=1
                if free[y,Z,X] and stand[Y,Z,X] and not seen[Y,Z,X]: seen[Y,Z,X]=1; q.append((Y,Z,X))
    return seen
s=(100+64,24+R,R)
while not stand[s]: s=(s[0]+1,s[1],s[2])
A=flood(s,0); B=flood(s,1)
for n,(x,y,z) in json.load(open('rooms.json')).items():
    b=(slice(max(1,int(y)+64-10),int(y)+64+16),slice(max(0,int(z)+R-12),int(z)+R+12),slice(max(0,int(x)+R-12),int(x)+R+12)); print(f'{n:32}',[int(x),int(y),int(z)],'reach',int(A[b].sum()),'return',int((A[b]&B[b]).sum()),'floor',int(stand[b].sum()))
