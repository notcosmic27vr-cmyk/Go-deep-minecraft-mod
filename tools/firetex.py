# Minecraft's own fire, redrawn as Go Deep's: glowing cubes with the sizes, colours and rise of its fireFlame effect. Every loop closes.
import numpy as np,cv2,os,json,sys
V='/home/claude/it/van/assets/minecraft/textures/'; O='/home/claude/tp/assets/minecraft/textures/'
OCT=np.array([(-.7,-1),(.7,-1),(1,-.7),(1,.7),(.7,1),(-.7,1),(-1,.7),(-1,-.7)])
SZ=dict(core=[(0,0,3.72),(.532,1,-.63),(1,0,-.07)],stream=[(0,.425,1.96),(.536,1,-.91),(1,.545,-.21)],ember=[(0,.201,1.96),(.526,1,-.61),(1,0,-.21)])
def curve(k,t):
    for (a,p,m),(b,q,n) in zip(k,k[1:]):
        if t<=b: w=b-a; u=(t-a)/w; return max(0,(2*u**3-3*u*u+1)*p+(u**3-2*u*u+u)*w*m+(3*u*u-2*u**3)*q+(u**3-u*u)*w*n)
PAL={'fire':((255,84,0),(255,229,73),(255,204,0)),'soul':((0,120,215),(120,240,255),(60,205,255)),'copper':((40,150,60),(160,245,130),(100,215,90))}
def cube(img,x,y,h,ang,col,sx,sy,S,wrap):
    c,s=np.cos(ang),np.sin(ang); P=OCT@np.array([[c,s],[-s,c]])*h*[sx,sy]
    for d in ((-1,0,1) if wrap else (0,)):
        Q=((P+[x+d,y])*S*16).round().astype('i4'); cv2.fillPoly(img,[Q],col+(255,),cv2.LINE_AA,4)
def strip(seed,pal,frames,dt,wide,wrap,sx,sy,S=64,k=3):
    r=np.random.default_rng(seed); T=frames*dt; B=[]
    #        layer, lives, half size, rises to, how many alive at once
    for n,L,hs,H,cnt in (('stream',1.0,.125,1.0,10*k),('core',.6,.085,.5,10*k),('ember',1.2,.022,1.0,6*k)):
        for i in range(max(2,round(cnt*T/L/3))): B.append((n,L,hs*r.uniform(.85,1.1),H*r.uniform(.75,1.08),((i+r.random())/max(2,round(cnt*T/L/3)))*T,r.random() if wrap else .5+(r.random()-.5)*wide*(1.5 if n=='ember' else 1),r.uniform(0,6.28),r.uniform(-3.4,3.4),r.uniform(0,.10)))
    out=[]
    for f in range(frames):
        im=np.zeros((S*2,S*2,4),'u1'); im[...,:3]=pal[0]
        for n,L,hs,H,t0,x,ang,sp,y0 in B:
            for w in (0,1):
                t=(f*dt-t0)%T+w*T
                if t>=L: continue
                u=t/L; h=hs*curve(SZ[n],u)*(1 if n!='stream' or u<.517 else (1-u)/.483)
                if h<.006: continue
                y=1-(y0+(H-y0)*u**1.45)+h*sy*.2; xx=x+(np.sin(t*7+ang)*.03 if n=='ember' else 0)
                if not wrap: xx=.5+(xx-.5)*(1-.35*u)
                cube(im,xx,y,h,ang+sp*t,pal[{'stream':0,'core':1,'ember':2}[n]],sx,sy,S*2,wrap)
        a=im[...,3:]/255.; q=cv2.resize(np.dstack([im[...,:3],im[...,3:]]),(S,S),interpolation=cv2.INTER_AREA); q[...,3]=np.where(q[...,3]>110,255,0); out.append(q)
    return np.vstack(out)
def put(n,im,meta=None):
    os.makedirs(os.path.dirname(O+n),exist_ok=True); cv2.imwrite(O+n+'.png',cv2.cvtColor(im,cv2.COLOR_RGBA2BGRA))
    if meta is not None: json.dump(meta,open(O+n+'.png.mcmeta','w'))
def van(n): return cv2.cvtColor(cv2.imread(V+n+'.png',cv2.IMREAD_UNCHANGED) if cv2.imread(V+n+'.png',-1).shape[2]==4 else cv2.cvtColor(cv2.imread(V+n+'.png',-1),cv2.COLOR_BGR2BGRA),cv2.COLOR_BGRA2RGBA)
def glow(n,pal):       # embers painted into a block: same spots, Go Deep's colours
    a=van(n); f=a[...,:3].astype(int); hot=(f.max(2)>140)&(f.max(2)-f.min(2)>95); l=f.sum(2); 
    for lo,hi,c in((0,370,pal[0]),(370,480,pal[2]),(480,999,pal[1])): a[hot&(l>=lo)&(l<hi),:3]=c
    p=V+n+'.png.mcmeta'; put(n,a,json.load(open(p)) if os.path.exists(p) else None)
if __name__=='__main__':
    for a,p in(('','fire'),('soul_','soul')):
        for i in (0,1): put(f'block/{a}fire_{i}',strip(5+i,PAL[p],32,.05,1,True,1,1/1.4),{'animation':{}})
        put(f'block/{a}campfire_fire',strip(9,PAL[p],16,.1,.42,False,.78,1,k=3),{'animation':{'frametime':2}}); glow(f'block/{a}campfire_log_lit',PAL[p])
    for n,p in(('torch','fire'),('soul_torch','soul'),('copper_torch','copper')):
        a=van('block/'+n); a[6,7,:3]=PAL[p][1]; a[6,8,:3]=PAL[p][0]; a[7,7,:3]=PAL[p][1]; a[7,8,:3]=PAL[p][2]; put('block/'+n,a)
    for n,p in(('flame','fire'),('soul_fire_flame','soul'),('copper_fire_flame','copper'),('lava','fire')):
        im=np.zeros((128,128,4),'u1'); im[...,:3]=PAL[p][1 if n!='lava' else 0]; cube(im,.5,.5,.32,.35,PAL[p][1 if n!='lava' else 0],1,1,128,False); put('particle/'+n,cv2.resize(im,(32,32),interpolation=cv2.INTER_AREA))
    for a,p in(('','fire'),('soul_','soul')):       # the campfire item: its logs, Go Deep's flame
        i=van(f'item/{a}campfire'); i=np.repeat(np.repeat(i,4,0),4,1); f=strip(9,PAL[p],16,.1,.42,False,1,1)[64*5:64*6]; f=cv2.resize(f,(44,44),interpolation=cv2.INTER_AREA); logs=i.copy(); logs[:36]=0
        rgb=i[...,:3].astype(int); hot=(rgb.max(2)>150)&(rgb.max(2)-rgb.min(2)>110) if p=='fire' else (rgb[...,2]>rgb[...,0]+25); hot|=rgb.min(2)>170; logs[hot]=(74,56,33,255); logs[:36]=0; q=np.zeros_like(i); q[2:46,10:54]=f; m=logs[...,3]>0; q[m]=logs[m]; put(f'item/{a}campfire',q)
