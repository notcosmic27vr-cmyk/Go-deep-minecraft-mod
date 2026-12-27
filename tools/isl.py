# Blocky versions of the background islands: one mesh each, world aligned, only the faces the map can ever see.
import numpy as np,math,pickle
def voxels(v,tris):
    lo=np.floor(v.min(0)).astype(int)-1; n=np.ceil(v.max(0)).astype(int)-lo+2; win=np.zeros((n[1]+1,n[2],n[0]),'i4'); v=v-lo
    for t in tris:
        a,b,c=v[t]; d=(b[2]-c[2])*(a[0]-c[0])+(c[0]-b[0])*(a[2]-c[2])
        if abs(d)<1e-9: continue
        x0,x1=int(min(a[0],b[0],c[0])-.5),int(math.ceil(max(a[0],b[0],c[0])+.5)); z0,z1=int(min(a[2],b[2],c[2])-.5),int(math.ceil(max(a[2],b[2],c[2])+.5)); X,Z=np.meshgrid(np.arange(max(0,x0),min(x1,n[0]))+.5003,np.arange(max(0,z0),min(z1,n[2]))+.5007)
        u=((b[2]-c[2])*(X-c[0])+(c[0]-b[0])*(Z-c[2]))/d; w=((c[2]-a[2])*(X-c[0])+(a[0]-c[0])*(Z-c[2]))/d; k=(u>=0)&(w>=0)&(u+w<=1)
        if k.any(): Y=np.clip(np.round(u*a[1]+w*b[1]+(1-u-w)*c[1]),0,n[1]).astype(int)[k]; np.add.at(win,(Y,Z[k].astype(int),X[k].astype(int)),1 if d>0 else -1)
    if (win.sum((1,2))*np.arange(n[1]+1)).sum()>0: win=-win
    f=np.zeros((n[1],n[2],n[0]),bool); run=np.zeros(win.shape[1:],int)
    for y in range(n[1]): run=np.maximum(0,run+win[y]); f[y]=run>0
    f[-1]=False; return lo,f
def island(M,m,vox,Y0,layers=(1,3,8)):
    """-> origin (blocks), quads [(material, 4x3 corners in voxels)], voxel grid size"""
    v=(np.c_[m['v'],np.ones(len(m['v']))]@M.T)[:,:3]*[2,2,-2]+[0,Y0,0]; lo,f=voxels(v/vox,np.concatenate(m['subs'])); A=np.zeros(f.shape,'i1'); dep=np.zeros(f.shape[1:],int); col=np.zeros(f.shape[1:],int)
    for y in range(f.shape[0]-1,-1,-1): dep=np.where(f[y],dep+1,0); A[y]=np.where(f[y],1+sum((dep>k).astype(int) for k in layers),0)
    P=np.pad(A,1); Q=[]; o=lo*vox; hi=o+np.array(A.shape)[[2,0,1]]*vox
    for ax,s in ((0,1),(0,-1),(1,1),(1,-1),(2,1),(2,-1)):           # ax in x,y,z
        npax={0:2,1:0,2:1}[ax]; nb=np.roll(P,-s,npax)[1:-1,1:-1,1:-1]; F=np.where((A>0)&(nb==0),A,0); G=np.moveaxis(F,npax,0)
        for k in range(G.shape[0]):
            plane=o[ax]+(k+(s>0))*vox
            view=((-126,126),(28,230),(-126,126))[ax]                # where players can be
            if (view[1]<=plane if s>0 else view[0]>=plane): continue
            g=G[k].copy()
            while g.any():
                i,j=np.argwhere(g)[0]; c=g[i,j]; w=1
                while j+w<g.shape[1] and g[i,j+w]==c: w+=1
                h=1
                while i+h<g.shape[0] and (g[i+h,j:j+w]==c).all(): h+=1
                g[i:i+h,j:j+w]=0; q=k+(s>0)
                # remaining axes of G in order: from (y,z,x) without npax
                r=[a for a in (1,2,0) if a!=ax]; p=np.zeros((4,3)); p[:,ax]=q; p[:,r[0]]=[i,i+h,i+h,i]; p[:,r[1]]=[j,j,j+w,j+w]
                nrm=np.cross(p[1]-p[0],p[2]-p[1]); 
                if nrm[ax]*s<0: p=p[::-1]
                Q.append((int(c),p))
    return o,Q,A.shape
if __name__=='__main__':
    OB,BM=pickle.load(open('/mnt/user-data/uploads/Go Deep/Minecraft mod/work/bg.pkl','rb'))
    for vs in (4,5,6,8):
        c=[len(island(M,BM[q],vs,100)[1]) for _,M,q in OB]; print(vs,sum(c),max(c))
    d=[np.hypot(M[0,3],M[2,3])*2 for _,M,_ in OB]; print(np.percentile(d,[0,25,50,75,100]).round())
