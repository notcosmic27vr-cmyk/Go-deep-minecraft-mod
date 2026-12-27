# v11: no landmarks. Slow light and dark patches are evened out, the worst ones run over 24x24 blocks, and planks and bricks get their own shades
import cv2,numpy as np,glob,os,re,sys
C='/home/claude/tp/assets/minecraft/optifine/ctm/'; T='/home/claude/tp/assets/minecraft/textures/block/'; S='/home/claude/it/ctm_v10/'; R=np.random.default_rng(11)
if not os.path.exists(S): os.system(f'cp -r {C} {S}')
src=open('/home/claude/b/norepeat.py').read(); ns={'np':np,'cv2':cv2,'R':R}; body=src[src.index('def cut'):src.index('def save')]
for a,b in (("((src,src[:,::-1]) if flips else (src,))"," tuple(np.rot90(src,t).copy() for t in range(4))"),("for f,b in enumerate(big):","fs=[f for f in range(4) if f not in {last.get((j,(i-1)%n),(0,0,-1))[2],last.get(((j-1)%n,i),(0,0,-1))[2]}]\n            for f,b in [(f,big[f]) for f in fs]:"),("lim=best[0][0]*slack+1","lim=best[0][0]*slack+1")):       # never the same way round as the patch beside it, or it just copies the old floor
    assert a in body; body=body.replace(a,b)
exec(body,ns); quilt=ns['quilt']
def load(n):
    p=open(glob.glob(S+n+'/*.properties')[0]).read(); w,h=(int(re.search(k+r'=(\d+)',p)[1]) for k in('width','height')); g=[cv2.imread(f'{S}{n}/{i}.png')[...,:3] for i in range(w*h)]; return np.vstack([np.hstack(g[y*w:y*w+w]) for y in range(h)]).astype('f4'),w,p
def blur(a,s):
    h,w=a.shape[:2]; r=int(s*3); q=np.pad(a,((r,r),(r,r))+((0,0),)*(a.ndim-2),mode='wrap'); return cv2.GaussianBlur(q,(0,0),s)[r:r+h,r:r+w]
def flat(a,px,k,s=.8): lo=blur(a,s*px); return a*(a.mean((0,1))/lo)**k
def save(n,im,s,p,N):
    im=im.clip(0,255).round().astype('u1'); [os.remove(f) for f in glob.glob(C+n+'/*')]; assert im.shape[0]==N*s
    for i in range(N*N): cv2.imwrite(f'{C}{n}/{i}.png',im[i//N*s:i//N*s+s,i%N*s:i%N*s+s])
    p=re.sub(r'tiles=.*',f'tiles=0-{N*N-1}',p); p=re.sub(r'width=.*',f'width={N}',p); p=re.sub(r'height=.*',f'height={N}',p); open(f'{C}{n}/{n}.properties','w').write(p)
for n,k in dict(stone=.85,deepslate=.85,cobblestone=.5,smooth_stone=.6,dirt=.7,grass_block_top=.75,moss_block=.75,mycelium_top=.75,tuff=.75,clay=.7,sandstone=.7).items():
    a,w,p=load(n); save(n,flat(a,a.shape[0]//w,k),a.shape[0]//w,p,w)
# the soft ones: re-laid over 24x24 from patches turned different ways
for n,k in dict(coarse_dirt=.8,grass_block_top=.85,moss_block=.8,tuff=.8).items():
    a,w,p=load(n); a=flat(a,64,k,.5); q=quilt(a.clip(0,255).astype('u1'),1536,256,64,10,1.5,True); q=flat(q,64,.4,.8); save(n,q*a.mean((0,1))/q.mean((0,1)),64,p,24)
# mossy cobblestone: the new stone under many small patches of the new moss, each its own shape
def cur(n,N): return np.vstack([np.hstack([cv2.imread(f'{C}{n}/{y*N+x}.png')[...,:3] for x in range(N)]) for y in range(N)]).astype('f4')
m0,w,p=load('mossy_cobblestone'); al=np.clip(((m0[...,1]-m0[...,0])/np.maximum(m0.mean(2),1)+.10)/.30,0,1); ms=al>.6; share=ms.mean(); W=1536
st=np.tile(cv2.resize(cur('stone',12),(768,768),interpolation=cv2.INTER_AREA),(2,2,1)); mo=cur('moss_block',24); st*=m0[al<.2].mean(0)/st.mean((0,1)); mo*=m0[ms].mean(0)/mo.mean((0,1))
g=sum(b*(lambda x:x/x.std())(blur(R.normal(size=(W,W)).astype('f4'),s)) for s,b in((44,1),(18,.55),(6,.22),(2,.1))); dark=st.mean(2); g+=.35*(blur(dark,1.5)-dark.mean())/-dark.std()      # moss sits in the dark gaps first
t=np.quantile(g,1-share); A=np.clip((g-t)/.10+.5,0,1)[...,None]; print('moss share',round(float(share),3)); save('mossy_cobblestone',st*(1-A)+mo*A,64,p,24)
# planks and bricks: the game's own pieces, dealt out again over 12x12, each a touch lighter or darker
for n,bw in (('oak_planks',256),('bricks',128)):
    a,w,p=load(n); bh,H,Q=64,512,1536; L=np.tile(a,(1,2,1)); P=[L[r*bh:r*bh+bh,x+(r%2)*bw//2:x+(r%2)*bw//2+bw] for r in range(H//bh) for x in range(0,H,bw)]; out=np.zeros((Q,Q,3),'f4'); m=Q//bw; ids=np.full((Q//bh,m),-1); lv=np.array([q.mean() for q in P])
    for r in range(Q//bh):
        for c in range(m):
            no={int(v) for d in range(1,4) for e in range(-2,3) for v in(ids[(r-d)%len(ids),(c+e)%m],)}|{int(ids[r,(c-e)%m]) for e in(1,2)}; ok=[k for k in range(len(P)) if k not in no] or list(range(len(P))); k=ids[r,c]=int(R.choice(ok)); x=(np.arange(bw)+c*bw+(r%2)*bw//2)%Q; out[np.ix_(np.arange(r*bh,r*bh+bh),x)]=P[k]*R.uniform(.97,1.03)
    save(n,out*a.mean((0,1))/out.mean((0,1)),128,p,12)
for f in glob.glob(T+'*.png'):        # the plain one-block versions, for when connected textures are off
    n=os.path.basename(f)[:-4]
    if n in ('coarse_dirt','mossy_cobblestone','grass_block_top','moss_block','tuff','stone','deepslate','cobblestone','smooth_stone','dirt','clay','sandstone','mycelium_top'):
        o=cv2.imread(f,-1)
        if o.shape[2]==3: cv2.imwrite(f,cv2.resize(cv2.imread(f'{C}{n}/{13 if n not in ("mossy_cobblestone",) else int(np.argmin([abs(float((lambda z:((z[...,1]>z[...,0])).mean())(cv2.imread(C+n+f"/{i}.png")))-share) for i in range(576)]))}.png'),o.shape[1::-1],interpolation=cv2.INTER_AREA))
