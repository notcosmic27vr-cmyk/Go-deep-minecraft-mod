# draws every Go Deep item icon the way Minecraft does (including its limits on moving and scaling), plus wheat and the plot sign, straight from the jar
import json,struct,math,sys,zipfile,numpy as np,cv2
Z=zipfile.ZipFile(sys.argv[1]); S={}
for f in('godeep_meshes.bin','godeep_item_meshes.bin'):
    raw=Z.read(f); p=4
    for _ in range(struct.unpack('>I',raw[:4])[0]):
        n,=struct.unpack_from('>H',raw,p); k=raw[p+2:p+2+n].decode(); p+=2+n; c,l=struct.unpack_from('>HH',raw,p); p+=4+c*3; q=struct.unpack_from(f'>{l}I',raw,p); p+=4*l
        S[k]=(q,np.frombuffer(raw,'>i2',sum(q)*20,p).reshape(-1,4,5).astype('i4')); p+=sum(q)*40
A='assets/yeepmod/'; tex=lambda n:cv2.imdecode(np.frombuffer(Z.read(A+f'textures/{n}.png'),'u1'),-1)
def rot(x,y,z):
    x,y,z=map(math.radians,(x,y,z)); c,s=math.cos,math.sin
    return np.array([[1,0,0],[0,c(x),-s(x)],[0,s(x),c(x)]])@np.array([[c(y),0,s(y)],[0,1,0],[-s(y),0,c(y)]])@np.array([[c(z),-s(z),0],[s(z),c(z),0],[0,0,1]])
def draw(P,UV,T,N):          # P: quads in 0..1 slot space, z towards the viewer
    im=np.full((N,N,3),139,'f4'); zb=np.full((N,N),-1e9)
    for p,uv in zip(P,UV):
        n=np.cross(p[1]-p[0],p[2]-p[0]); l=np.linalg.norm(n)
        if l<1e-12: n=np.cross(p[2]-p[0],p[3]-p[0]); l=np.linalg.norm(n)
        if l<1e-12 or n[2]<=0: continue
        sh=.65+.2*n[1]/l+.15*n[2]/l
        for t in((0,1,2),(0,2,3)):
            a=p[list(t)]; u=uv[list(t)]; x=a[:,0]*N; y=(1-a[:,1])*N; d=(y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
            if abs(d)<1e-9: continue
            x0,x1,y0,y1=max(0,int(x.min())),min(N,int(x.max())+2),max(0,int(y.min())),min(N,int(y.max())+2)
            if x0>=x1 or y0>=y1: continue
            gx,gy=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5); w0=((y[1]-y[2])*(gx-x[2])+(x[2]-x[1])*(gy-y[2]))/d; w1=((y[2]-y[0])*(gx-x[2])+(x[0]-x[2])*(gy-y[2]))/d; w2=1-w0-w1
            z=w0*a[0,2]+w1*a[1,2]+w2*a[2,2]; H=T.shape[0]; tu=((w0*u[0,0]+w1*u[1,0]+w2*u[2,0])*H).astype(int).clip(0,H-1); tv=((w0*u[0,1]+w1*u[1,1]+w2*u[2,1])*H).astype(int).clip(0,H-1); c=T[tv,tu]
            k=(w0>=0)&(w1>=0)&(w2>=0)&(z>zb[y0:y1,x0:x1])&(c[...,3]>25); im[y0:y1,x0:x1][k]=c[k][:,:3]*sh; zb[y0:y1,x0:x1][k]=z[k]
    return im.clip(0,255).astype('u1'),(zb>-1e8).mean()
def get(k,l=None):
    q,a=S[k]; a=a if l is None else a[sum(q[:l]):sum(q[:l+1])]; return a[...,:3]/1024,(a[...,3:]&0xffff)/65535
if __name__=='__main__':
    ims=[]; bad=[]
    for x in json.load(open('items.json')):
        m=json.loads(Z.read(A+f"models/item/{x['id']}.json")); P,U=get(m['mesh']); T=tex(m['textures']['palette'].split(':')[1])
        for w in('gui','thirdperson_righthand','firstperson_righthand','ground','fixed'):
            g=m['display'][w]; tr=np.clip(np.array(g['translation'])/16,-5,5); sc=np.clip(g['scale'],-4,4); Q=((P-.5)*sc)@rot(*g['rotation']).T+tr+.5
            if w=='gui':
                i,cov=draw(Q,U,T,120); cv2.putText(i,x['title'][:18],(2,116),0,.33,(255,255,255),1); ims.append(i)
                if cov<.03 or Q[...,:2].min()<-.05 or Q[...,:2].max()>1.05: bad.append((x['id'],w,round(cov,3)))
            elif np.abs((Q.min((0,1))+Q.max((0,1)))/2-.5).max()>1.6: bad.append((x['id'],w,((Q.min((0,1))+Q.max((0,1)))/2).round(2).tolist()))
    while len(ims)%12: ims.append(ims[0]*0)
    print(len(ims),'bad',bad); cv2.imwrite('/home/claude/it/icons.png',np.vstack([np.hstack(ims[i:i+12]) for i in range(0,len(ims),12)]))
    o=[]
    for k in('gd_wheat_1','gd_wheat_2'):
        P,U=get(k); T=tex(f'block/wheat{k[-1]}'); r=[]; cv=[]
        for y in range(0,360,45): i,c=draw((P-[.5,.45,.5])*.8@rot(12,y,0).T+.5,U,T,220); r.append(i); cv.append(round(float(c),3))
        o.append(np.hstack(r)); print(k,'seen from 8 sides, share of the picture filled',cv)
    P,U=get('gd_plot_marker_sign',0); print('sign quads',len(P)); cv2.imwrite('/home/claude/it/ws.png',np.vstack(o))
