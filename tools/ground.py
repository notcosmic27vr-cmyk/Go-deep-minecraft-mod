# Large, low-contrast, non-repeating ground (12x12 blocks) for grass and dirt, from atlas slice 15
import numpy as np,cv2,os,glob
os.chdir('/home/claude/tp'); B='assets/minecraft/'; T=B+'textures/block/'; C=B+'optifine/ctm/'; N=64; K=12; S=N*K
at=cv2.imread('/home/claude/w/Atlas_Opaque.png')[...,0].reshape(-1,256,256).astype('f4')
src=cv2.resize(np.tile(at[15],(2,2)),None,fx=.75,fy=.75,interpolation=cv2.INTER_AREA)       # 3 blocks = 192px
def field(seed):
    r=np.random.default_rng(seed); acc=np.zeros((S,S),'f4'); wt=acc+1e-6; P=224
    w1=np.clip(np.minimum(np.arange(P),np.arange(P)[::-1])/36,0,1); w=np.outer(w1,w1).astype('f4')
    for gy in range(6):
        for gx in range(6):
            y,x=r.integers(0,150,2); p=np.rot90(src[y:y+P,x:x+P],r.integers(4)); p=p[:,::-1] if r.random()<.5 else p
            oy,ox=gy*S//6+r.integers(-30,30),gx*S//6+r.integers(-30,30); iy=(np.arange(P)+oy)%S; ix=(np.arange(P)+ox)%S; q=w*(.3+r.random())**3
            acc[np.ix_(iy,ix)]+=p*q; wt[np.ix_(iy,ix)]+=q
    f=acc/wt; f=(f-f.mean())/f.std(); return np.clip(f,-2.2,1.8)
def tint(f,rgb,amp,f2=None,rgb2=None):
    c=np.array(rgb[::-1],'f4')*(1+amp*f[...,None])
    if f2 is not None: m=np.clip(.5+.28*f2,0,1)[...,None]; c=c*(1-m)+np.array(rgb2[::-1],'f4')*(1+amp*f[...,None])*m
    return c.clip(0,255)
def ctm(name,img):
    d=C+name; os.makedirs(d,exist_ok=True); [os.remove(f) for f in glob.glob(d+'/*')]
    for i in range(K*K): cv2.imwrite(f'{d}/{i}.png',img[i//K*N:i//K*N+N,i%K*N:i%K*N+N].round().astype('u1'))
    open(f'{d}/{name}.properties','w').write(f'method=repeat\nmatchTiles={name}\ntiles=0-{K*K-1}\nwidth={K}\nheight={K}\n'); cv2.imwrite(T+name+'.png',img[:N,:N].round().astype('u1'))
def paint(seed,base,layers):
    """Flat angular brush patches, wrapped so the 12x12-block sheet has no seams. layers: (count, length, width, colour change)"""
    r=np.random.default_rng(seed); im=np.full((S,S,3),base,'f4')
    for n,l,w,d in layers:
        for _ in range(n):
            c=r.uniform(0,S,2); a=r.choice([0,np.pi/2])+r.normal(0,.35); L=l*r.uniform(.5,1.3); W=w*r.uniform(.5,1.4); k=np.array(d)*r.uniform(-1,1)
            q=np.array([[-L,-W],[L*r.uniform(.7,1),-W*r.uniform(.6,1)],[L,W],[-L*r.uniform(.7,1),W*r.uniform(.6,1)]])/2@np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]])+c
            m=np.zeros((S,S),'u1')
            for dx in (-S,0,S):
                for dy in (-S,0,S): cv2.fillPoly(m,[np.round((q+[dx,dy])*16).astype('i4')],255,cv2.LINE_AA,4)
            im+=m[...,None]/255*k
        im=base+(im-base).clip(-3*np.abs(np.array(d)).max(),3*np.abs(np.array(d)).max())
    return cv2.GaussianBlur(np.tile(im,(3,3,1)),(0,0),.8)[S:2*S,S:2*S]
# colours and contrast measured from a Go Deep recording: grass, the topsoil under it, and the golden deeper dirt
base=lambda c:np.array(c,'f4')[::-1]; BGR=lambda c:c[::-1]
grass=paint(1,base((54,86,64)),[(160,190,90,BGR((1.6,1.9,1.5))),(300,60,16,BGR((1.9,2.4,1.9)))])
dirt=paint(2,base((88,70,55)),[(150,190,100,BGR((1.9,1.6,1.4))),(110,110,14,BGR((2.,1.9,1.7)))])
deep=paint(5,base((78,58,34)),[(140,200,110,BGR((5,3.8,1.2))),(90,150,26,BGR((6.5,5.2,1.4)))])
rng=np.random.default_rng(7); drop=np.zeros(S,int); x=0
while x<S:
    w=int(rng.integers(5,15)); w=S-x if S-x-w<5 else w; drop[x:x+w]=rng.integers(11,29); x+=w
yy=np.arange(N)[:,None]; side=dirt.copy()
for r in range(K):
    p=slice(r*N,r*N+N); e=lambda a,b:((yy>=drop[None]+a)&(yy<drop[None]+b))[...,None]
    side[p]=np.where(e(-99,-3),grass[p],np.where(e(-3,0),grass[p]*.82,np.where(e(0,3),dirt[p]*.75,dirt[p])))
ctm('grass_block_top',grass); ctm('dirt',dirt); ctm('grass_block_side',side)
ctm('coarse_dirt',deep)       # deeper dirt
import json; json.dump({"variants":{"":{"model":"minecraft:block/coarse_dirt"}}},open(B+'blockstates/coarse_dirt.json','w'))
# preview: 48 block wide field in perspective, old vs new, and dirt next to the real frame
old=cv2.imread('/tmp/oldgrass.png'); 
def persp(t,px,blocks):
    H,W=420,850; Y,X=np.mgrid[0:H,0:W].astype('f4'); z=14*60/(Y+18); u=((X-W/2)/W*1.3*z)%blocks; v=z%blocks
    big=cv2.copyMakeBorder(t,0,4,0,4,cv2.BORDER_WRAP); return cv2.remap(cv2.GaussianBlur(big,(0,0),.7),u*px,v*px,cv2.INTER_LINEAR)
V=[cv2.imread(f'/tmp/f{i}.png') for i in (1,5)]
lab=lambda im,t:cv2.putText(cv2.resize(im,(424,420)).copy(),t,(10,30),0,.7,(255,255,255),2,cv2.LINE_AA)
k=lambda t,m:(t[:420,:424]*m).clip(0,255).astype('u1')
cv2.imwrite('/tmp/g.png',np.vstack([np.hstack([persp(old,160,3),persp(grass.astype('u1'),N,K)]),np.hstack([lab(V[0][20:320,100:640],'real topsoil'),lab(k(dirt,.88),'dirt'),lab(V[1][60:330,130:620],'real deeper dirt'),lab(k(deep,.8),'coarse dirt'),np.zeros((420,4,3),'u1')]),cv2.resize(side[:192,:768].astype('u1'),(1700,425))]))
