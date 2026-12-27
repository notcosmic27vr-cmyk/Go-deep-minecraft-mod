# stone, deepslate, smooth stone and cobblestone over 12x12 blocks instead of 3x3 or 4x4, so floors don't show a repeat
import cv2,numpy as np,glob,os,re,sys
tp='/home/claude/tp/assets/minecraft/'; C=tp+'optifine/ctm/'; S0='/home/claude/it/ctm_old/'; N=12; R=np.random.default_rng(7)
if not os.path.exists(S0): os.system(f'mkdir -p {S0}; cp -r {C}stone {C}deepslate {C}smooth_stone {C}cobblestone {C}mossy_cobblestone {S0}')
def load(n):
    p=open(glob.glob(S0+n+'/*.properties')[0]).read(); w,h=(int(re.search(k+r'=(\d+)',p)[1]) for k in('width','height')); g=[cv2.imread(f'{S0}{n}/{i}.png')[...,:3] for i in range(w*h)]; return np.vstack([np.hstack(g[y*w:y*w+w]) for y in range(h)]),w,p
def cut(e):                 # cheapest seam from top to bottom; True = keep the new patch (right of it)
    c=e.copy()
    for y in range(1,len(c)): m=np.pad(c[y-1],1,constant_values=1e18); c[y]+=np.minimum(np.minimum(m[:-2],m[1:-1]),m[2:])
    o=np.zeros(e.shape,bool); x=int(c[-1].argmin())
    for y in range(len(c)-1,-1,-1):
        o[y,x:]=True
        if y: a=max(0,x-1); x=a+int(c[y-1,a:x+2].argmin())
    return o
def quilt(src,size,P,O,pick=12,slack=1.25,flips=False):    # image quilting on a torus
    st=P-O; n=size//st; assert n*st==size; h,w=src.shape[:2]; out=np.zeros((size,size,3),'f4'); done=np.zeros((size,size),bool); last={}
    big=[np.tile(f,(3,3,1))[:h+P,:w+P].astype('f4') for f in((src,src[:,::-1]) if flips else (src,))]
    for j in range(n):
        for i in range(n):
            ys=(np.arange(P)+j*st)%size; xs=(np.arange(P)+i*st)%size; old=out[np.ix_(ys,xs)]; m=done[np.ix_(ys,xs)]; best=[]
            for f,b in enumerate(big):
                if m.any(): e=np.maximum(0,np.nan_to_num(cv2.matchTemplate(b,old.astype("f4"),cv2.TM_SQDIFF,mask=np.repeat(m[...,None],3,2).astype("f4"))[:h,:w],nan=1e15,posinf=1e15))
                else: e=R.random((h,w))
                for (a,bb,ff) in [v for k,v in last.items() if max(min(abs(k[0]-j),n-abs(k[0]-j)),min(abs(k[1]-i),n-abs(k[1]-i)))<=2]:       # not the same bit as a neighbour
                    if ff==f:
                        dy=np.abs((np.arange(h)-a+h//2)%h-h//2)[:,None]; dx=np.abs((np.arange(w)-bb+w//2)%w-w//2)[None]; e=np.where((dy<st*.4)&(dx<st*.4),e+1e12,e)
                k=np.argpartition(e.ravel(),pick)[:pick]; best+=[(float(e.ravel()[q]),f,*np.unravel_index(q,e.shape)) for q in k]
            best.sort(); lim=best[0][0]*slack+1; c=[b for b in best if b[0]<=lim] or best[:1]; _,f,y,x=c[R.integers(len(c))]; last[j,i]=(y,x,f); new=big[f][y:y+P,x:x+P]; k=np.ones((P,P),bool); d=((new-old)**2).sum(2)
            if m[P//2,:O].all(): k[:,:O]&=cut(d[:,:O])
            if m[:O,P//2].all(): k[:O]&=cut(d[:O].T).T
            if m[P//2,-O:].all(): k[:,-O:]&=cut(d[:,-O:][:,::-1])[:,::-1]
            if m[-O:,P//2].all(): k[-O:]&=cut(d[-O:][::-1].T).T[::-1]
            k|=~m; a=cv2.GaussianBlur(k.astype('f4'),(0,0),1.2); a[~m]=1; out[np.ix_(ys,xs)]=old*(1-a[...,None])+new*a[...,None]; done[np.ix_(ys,xs)]=True
    return out
def soft(size,amt,cells):   # slow light and dark patches that wrap round
    g=R.normal(size=(cells,cells)).astype('f4'); g=cv2.resize(np.tile(g,(3,3)),(size*3,size*3),interpolation=cv2.INTER_CUBIC)[size:2*size,size:2*size]; return 1+amt*(g/g.std())
def save(n,im,s,p,small=None):
    im=im.clip(0,255).round().astype('u1'); [os.remove(f) for f in glob.glob(C+n+'/*')]
    for i in range(N*N): cv2.imwrite(f'{C}{n}/{i}.png',im[i//N*s:i//N*s+s,i%N*s:i%N*s+s])
    p=re.sub(r'tiles=.*',f'tiles=0-{N*N-1}',p); p=re.sub(r'width=.*',f'width={N}',p); p=re.sub(r'height=.*',f'height={N}',p); open(f'{C}{n}/{n}.properties','w').write(p)
SZ=96; W=N*SZ
st,w,p=load('stone'); st=cv2.resize(st,(w*SZ,w*SZ),interpolation=cv2.INTER_AREA); q=quilt(st,W,192,48); q*=st.mean()/q.mean(); new=q*soft(W,.02,6)[...,None]; save('stone',new,SZ,p)
d,w,p2=load('deepslate'); m=new/new.mean((0,1)); dm=d.astype('f4').reshape(-1,3); g=m.mean(2); g=(g-1)*(dm.mean(1).std()/dm.mean()/g.std())+1; save('deepslate',g[...,None]*dm.mean(0),SZ,p2)
s,w,p=load('smooth_stone'); s=cv2.resize(s,(w*SZ,w*SZ),interpolation=cv2.INTER_AREA); q=quilt(s,W,144,48,4000,9,True); save('smooth_stone',q*soft(W,.008,5)[...,None]*s.mean()/q.mean(),SZ,p)
# cobblestone: same bricks as the game, but every brick gets its own shade
c,w,p=load('cobblestone'); c=cv2.resize(c,(w*SZ,w*SZ),interpolation=cv2.INTER_AREA); T=np.tile(c,(3,3,1)).astype('f4'); g=T.mean(2); loc=cv2.blur(np.tile(g,(3,3)),(61,61))[W:2*W,W:2*W]
h=c.shape[0]; cf=c.astype('f4'); mort=np.median(cf[cf.mean(2)>np.percentile(cf.mean(2),85)],0); hue=np.abs(cf-mort).max(2); solid=np.tile((hue>5.5).astype('u1'),(3,3)); solid=cv2.morphologyEx(solid,cv2.MORPH_OPEN,np.ones((5,5),'u1'))     # the mortar is one flat light colour
nl,lab,stt,_=cv2.connectedComponentsWithStats(solid,connectivity=4); par=list(range(nl))
def root(a):
    while par[a]!=a: a=par[a]
    return a
for a,b in [*zip(lab[0],lab[-1]),*zip(lab[:,0],lab[:,-1])]:       # bricks that carry on over the edge
    if a and b: par[root(int(a))]=root(int(b))
lab=np.array([root(i) for i in range(nl)])[lab]; gg=T.mean(2); n_=np.bincount(lab.ravel(),minlength=nl); m=np.bincount(lab.ravel(),gg.ravel(),nl)/np.maximum(n_,1); ok=n_>150; ok[lab[solid==0]]=False
vals=m[ok]; tgt=R.permutation(vals); f=np.ones(nl,'f4'); f[ok]=np.clip(tgt/m[ok],.7,1.4); print('bricks',ok.sum(),'shades',vals.min().round(),vals.max().round(),'mortar',mort)
F=cv2.GaussianBlur(f[lab],(0,0),1.); assert np.isfinite(F).all(); a=T*F[...,None]; save('cobblestone',a,SZ,p)
# mossy cobblestone: the same moss over the new stone
mo,w,p=load('mossy_cobblestone'); mo=cv2.resize(mo,(W,W),interpolation=cv2.INTER_AREA).astype('f4'); al=np.clip(((mo[...,1]-mo[...,0])/np.maximum(mo.mean(2),1)+.10)/.30,0,1)[...,None]; moss=al>.6; base=new*(mo[~moss[...,0]].mean(0)/new.mean((0,1))); print('moss',mo.shape,np.isnan(mo).sum(),np.isnan(new).sum(),np.isnan(al).sum(),moss.mean(),new.dtype); save('mossy_cobblestone',base*(1-al)+mo*al,SZ,p)
for n in('stone','deepslate','smooth_stone','cobblestone','mossy_cobblestone'): 
    if os.path.exists(tp+f'textures/block/{n}.png'): cv2.imwrite(tp+f'textures/block/{n}.png',cv2.resize(cv2.imread(C+n+'/13.png'),(96,96)))
