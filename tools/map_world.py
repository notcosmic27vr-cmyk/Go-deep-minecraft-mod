# Builds the Go Deep surface as a Minecraft world: terrain shapes, hub, plots, trees and the first caves, from the game's own scene.
import pickle,re,struct,zlib,gzip,os,json,math,sys,collections,shutil,numpy as np
S,BL=pickle.load(open('/mnt/user-data/uploads/Go Deep/Minecraft mod/work/scene.pkl','rb')); GP,GM,GX=pickle.load(open('/home/claude/x/gd.pkl','rb'))
J='/home/claude/b/jar/'; Y0=100; R=126; HB=160; H0=72                      # surface height, half width in blocks, depth in blocks (1 m = 2 blocks)
X0,Z0=-R,-R; H=(-64,320)
pal=['minecraft:air']; pid={'minecraft:air':0}
def B(n):
    if n not in pid: pid[n]=len(pal); pal.append(n)
    return pid[n]
W=np.zeros((384,2*R,2*R),'i4')                                         # y,z,x
xs=(np.arange(-R,R)+.5)/2; ys=(np.arange(-64,320)-Y0+.5)/2            # game metres at block centres; game z = -minecraft z
# ---- gradient noise in the same spirit as the game's (its exact noise is not in the files)
rng=np.random.default_rng(5); PERM=rng.permutation(256); GR=rng.normal(size=(256,3)); GR/=np.linalg.norm(GR,axis=1)[:,None]
def noise(p,seed):
    p=p+seed*17.3; i=np.floor(p).astype(int); f=p-i; u=f*f*(3-2*f); r=0
    for c in range(8):
        o=np.array([c&1,c>>1&1,c>>2&1]); h=PERM[(PERM[(PERM[(i[...,0]+o[0])&255]+i[...,1]+o[1])&255]+i[...,2]+o[2])&255]; w=np.prod(np.where(o,u,1-u),-1); r=r+w*((f-o)*GR[h]).sum(-1)
    return r*1.6
def num(s,k,d=0.): 
    m=re.search(r'\n\s*'+k+r': (-?[\d.eE+-]+)',s); return float(m[1]) if m else d
def v3(s,k,d=(1,1,1)):
    m=re.search(k+r': \{x: ([^,]+), y: ([^,]+), z: ([^}]+)\}',s); return np.array([float(x) for x in m.groups()]) if m else np.array(d,float)
def shape(t,s,M,mat):
    """apply one terrain shape to the block array"""
    head,tail=s.split('  SmoothingRadius:')[0],s.split('  SmoothingRadius:')[1]; mode=int(num(s,'Mode')); prim=int(num(s,'PrimaryMaterial'))
    sm=re.search(r'SecondaryMaterial:\s+Mode: (\d)\s+Material: (\d+)\s+Angle: ([\d.]+)',s); sec=(int(sm[1]),int(sm[2]),float(sm[3])); smooth=float(tail.split('\n')[0])
    sz=v3(s,'  Size'); r=num(s,'Radius',1); h=num(s,'Height',1)
    ext={'Box':sz/2,'Sphere':np.array([r]*3),'Hemisphere':np.array([r]*3),'Cylinder':np.array([r,h/2,r])}.get(t); 
    if t=='Semicylinder': ext=np.array([r,r,h/2])
    if t=='Torus': ext=np.array([num(s,'MajorRadius')+num(s,'TubeRadius'),num(s,'TubeRadius'),num(s,'MajorRadius')+num(s,'TubeRadius')])
    if t in('Spline','Tunnel'): return
    if t=='TruncatedCone': rr=max(num(s,'BottomRadius'),num(s,'TopRadius')); ext=np.array([rr,h,rr])
    amp=num(tail,'Amplitude') if 'Enabled: 1' in tail else 0; amax=amp*v3(tail,'AmplitudeAxes').max()
    c=np.array([[a,b,d] for a in(-1,1) for b in(-1,1) for d in(-1,1)])*(ext+amax+smooth+.6); w=c@M[:3,:3].T+M[:3,3]
    lo,hi=w.min(0),w.max(0); ix=np.where((xs>=lo[0])&(xs<=hi[0]))[0]; iy=np.where((ys>=lo[1])&(ys<=hi[1]))[0]; iz=np.where((-xs>=lo[2])&(-xs<=hi[2]))[0]
    if not(len(ix) and len(iy) and len(iz)): return
    sl=np.ix_(iy,iz,ix); P=np.stack(np.broadcast_arrays(xs[ix][None,None],ys[iy][:,None,None],-xs[iz][None,:,None]),-1); sc=np.linalg.norm(M[:3,:3],axis=0); Q=(P-M[:3,3])@np.linalg.inv(M[:3,:3]).T
    if t=='Box': d=np.abs(Q)-sz/2; dist=np.maximum(d,0); dist=np.linalg.norm(dist*sc,axis=-1)+np.minimum((d*sc).max(-1),0)
    elif t=='Sphere': dist=(np.linalg.norm(Q,axis=-1)-r)*sc.min()
    elif t=='Hemisphere': dist=np.maximum((np.linalg.norm(Q,axis=-1)-r)*sc.min(),-Q[...,1]*sc[1])
    elif t=='Semicylinder': dist=np.maximum(np.maximum((np.hypot(Q[...,0],Q[...,1])-r)*sc[0],-Q[...,1]*sc[1]),(np.abs(Q[...,2])-h/2)*sc[2])
    elif t=='Torus': dist=(np.hypot(np.hypot(Q[...,0],Q[...,2])-num(s,'MajorRadius'),Q[...,1])-num(s,'TubeRadius'))*sc.min()
    elif t=='Cylinder': dist=np.maximum((np.hypot(Q[...,0],Q[...,2])-r)*sc[0],(np.abs(Q[...,1])-h/2)*sc[1])
    else:
        b,tp,e,pv=num(s,'BottomRadius'),num(s,'TopRadius'),num(s,'RadiusCurveExponent',1),num(s,'Pivot',.5); y=Q[...,1]/h+pv; rad=b+(tp-b)*np.clip(y,0,1)**e
        slope=abs(tp-b)/h; dist=np.maximum((np.hypot(Q[...,0],Q[...,2])-rad)*sc[0]/math.hypot(1,slope),np.maximum(-y,y-1)*h*sc[1])
    if amp:
        f=num(tail,'Frequency',1)*v3(tail,'FrequencyAxes'); sd=num(tail,'Seed'); n=sum(noise(P*f*num(tail,'Lacunarity',2)**o,sd+o*3)*.5**o for o in range(int(num(tail,'Octaves',1)))); dist=dist-n*amax
    ins=dist<=0; cur=W[sl]; mask=mode2=None
    if 'Coverage' in head and re.search(r'Thickness: [\d.]+\s+Noise:\s+Enabled: 1',head) and mode==2:
        nh=head.split('  Noise:')[1]; ins&=(noise(P*num(nh,'Frequency',1)*v3(nh,'FrequencyAxes'),num(nh,'Seed')+9)*.5+.5)<=.25+.5*num(nh,'Coverage',1)
    if CAVE and mode and sec[0] and sec[1]: TOPS.append((sl,ins,mat(sec[1])))
    if mode==0: cur=np.where(ins,0,cur)
    elif mode==2 and prim==0: return
    elif mat(prim) is None: return
    elif mode==1: cur=np.where(ins,mat(prim),cur)
    else: cur=np.where(ins&(cur>0),mat(prim),cur)
    W[sl]=cur
    if mode==1 and sec[0]==1: TOP.append((sl,ins,mat(sec[1]),sec[2]))
MAT={1:'minecraft:grass_block[snowy=false]',2:'minecraft:grass_block[snowy=false]',3:'minecraft:coarse_dirt',4:'minecraft:dirt',5:'minecraft:coarse_dirt',8:'minecraft:stone',9:'minecraft:stone',16:'minecraft:moss_block',17:'minecraft:moss_block'}
def surf(m): return B(MAT[m]) if m in MAT else None
def prims(L,mat,pre=''):
    for p,M,a,c in L:
        if not a or not p.startswith(pre) or re.search('/BlockySkyIsland_[23]',p): continue
        for t,s in c.items():
            if t.startswith('TerrainPrimitive_') and 'Empty' not in t and 'Spectrum' not in t: 
                if not CAVE and num(s,'Mode')==2 and int(num(s,'PrimaryMaterial'))==0: continue
                shape(t[17:],s,M,mat)
TOP=[]; TOPS=[]; CAVE=False; G=S['Game']
# ---- the ground: a square slab like the game's plot of land, soil then deeper dirt then rock
iy=lambda m: int(round(m*2))+Y0+64
yy=np.arange(384)-64-Y0
P=np.stack(np.broadcast_arrays(xs[None,None],((np.arange(384)-64-Y0+.5)/2)[:,None,None],-xs[None,:,None]),-1)
low=slice(iy(-HB/2),iy(0)); n1=noise(P[low]*.09,1)*2.2; d=-(P[low][...,1]); n2=noise(P[low]*.12,4)
W[low]=np.where(d<4+n1,B('minecraft:dirt'),np.where(d<11+n1*1.6,B('minecraft:coarse_dirt'),B('minecraft:stone')))
W[low]=np.where((d>9)&(n2>.42),B('minecraft:coarse_dirt'),W[low]); W[iy(0)-1]=B(MAT[1])
for o,f,t,dm in (('coal_ore',.33,.56,5),('iron_ore',.35,.6,9),('copper_ore',.31,.6,7),('clay',.2,.62,3)):       # Go Deep's own ores, in small clumps
    q=noise(P[low]*f*1.7,{'coal_ore':11,'iron_ore':23,'copper_ore':31,'clay':43}[o]); W[low]=np.where((q>t)&(d>dm),B('minecraft:'+o),W[low])
# below about 70 blocks: the mushroom caves' hard rock with seams of the weaker one
deepz=d>36+n1*1.5; n3=noise(P[low]*.09,6); W[low]=np.where(deepz,np.where(n3>.3,B('minecraft:tuff'),np.where(np.isin(W[low],[B('minecraft:'+o) for o in ('coal_ore','iron_ore','copper_ore')]),W[low],B('minecraft:deepslate[axis=y]'))),W[low])
for o in ('coal_ore','iron_ore','copper_ore'): W[low]=np.where(deepz&(W[low]==B('minecraft:'+o)),B('minecraft:deepslate_'+o),W[low])
prims(G,surf,'/BiomeManager/Surface')
# grass on top wherever the slope allows it
for sl,ins,m,ang in TOP:
    cur=W[sl]; full=W; up=np.zeros_like(cur); iy_=sl[0]; up=W[np.minimum(iy_+1,383),sl[1],sl[2]]; cur=np.where(ins&(cur>0)&(up==0)&(cur!=B('minecraft:stone')|(ang>40)),m,cur); W[sl]=cur
# ---- caves: the game's entrance under the hub, then its own cave rooms joined by tunnels
cave=lambda m:{4:0,5:B('minecraft:coarse_dirt'),17:B('minecraft:mossy_cobblestone'),16:B('minecraft:moss_block')}.get(m,B('minecraft:stone'))
mush=lambda m:{4:0,2:0,8:B('minecraft:deepslate[axis=y]'),18:B('minecraft:mycelium[snowy=false]'),19:B('minecraft:tuff')}.get(m,B('minecraft:deepslate[axis=y]'))
CAVE=True
prims(G,cave,'/BiomeManager/Biome_0')
def bounds(L):
    lo,hi=np.full(3,1e9),np.full(3,-1e9)
    for p,M,a,c in L:
        for t,s in c.items():
            if t.startswith('TerrainPrimitive_') and 'Empty' not in t and num(s,'Mode')==0:
                r=max(num(s,'Radius'),num(s,'BottomRadius'),num(s,'TopRadius'),num(s,'Height')/2,(v3(s,'  Size',(0,0,0))/2).max())*np.linalg.norm(M[:3,:3],axis=0).max(); lo=np.minimum(lo,M[:3,3]-r); hi=np.maximum(hi,M[:3,3]+r)
    return lo,hi
ROOMS=[]; spots=[('cavern_b0_lg_complex_0',-34,-17,-30),('cavern_b0_lg_centerPOI_1',36,-19,-28),('cavern_b0_lg_simple_0',38,-17,32),('cavern_b0_lg_complex_4',-36,-20,32),('cavern_b0_md_simple_1',0,-14,34),('cavern_b0_md_simple_0',-2,-15,-36),('cavern_b0_treasure_frogSwamp',-42,-24,0),('cavern_b0_lg_traverse_0',34,-24,2),('cavern_b0_sm_complex_1',14,-20,-14),('cavern_b0_sm_simple_0',-16,-19,14)]
placed=[]
for n,x,y,z in spots:
    L=S[n]; r0=L[0][1]; lo,hi=bounds(L); c=(lo+hi)/2; T=np.eye(4); tgt=np.array([x,y,z],float); half=(hi-lo)/2; tgt[1]=np.clip(tgt[1],-H0/2+2.5+min(half[1],14),-4.5-min(half[1],12)); tgt[[0,2]]=np.clip(tgt[[0,2]],-61+half[[0,2]].clip(0,40),61-half[[0,2]].clip(0,40)); T[:3,3]=tgt-c
    L2=[(p,T@M,a,c_) for p,M,a,c_ in L]; before=W.copy(); prims(L2,cave); ROOMS.append((n,tgt,L2)); changed=(before>0)&(W==0); print(n,tgt.round(1),half.round(1),'dug',int(changed.sum()))
SP1=[('cavern_b1_entrance',0,-50,4),('cavern_b1_lg_trench_0',30,-60,-30),('cavern_b1_md_simple_0',-36,-55,-32),('cavern_b1_md_simple_1',-36,-60,32),('cavern_b1_md_simple_2',36,-54,34),('cavern_b1_sm_simple_0',-2,-64,-38),('cavern_b1_sm_simple_2',0,-62,40),('cavern_b1_sm_simple_1',42,-64,4)]; n0=len(ROOMS)
for n,x,y,z in SP1:
    L=S[n]; lo,hi=bounds(L); c=(lo+hi)/2; T=np.eye(4); tgt=np.array([x,y,z],float); half=(hi-lo)/2; tgt[1]=np.clip(tgt[1],-HB/2+2.5+min(half[1],15),-39-min(half[1],10)); tgt[[0,2]]=np.clip(tgt[[0,2]],-61+half[[0,2]].clip(0,40),61-half[[0,2]].clip(0,40)); T[:3,3]=tgt-c
    L2=[(p,T@M,a,c_) for p,M,a,c_ in L]; before=W.copy(); prims(L2,mush); ROOMS.append((n,tgt,L2)); print(n,tgt.round(1),half.round(1),'dug',int(((before>0)&(W==0)).sum()))
def tunnel(a,b,r=1.9):
    a,b=np.array(a,float),np.array(b,float); n=int(np.linalg.norm(b-a)*2)+2; side=np.cross(b-a,[0,1,0]); side/=max(1e-6,np.linalg.norm(side)); 
    for i in range(n+1):
        t=i/n; p=a+(b-a)*t+side*math.sin(t*math.pi*2)*3.2+np.array([0,math.sin(t*math.pi*3)*.7,0]); q=r*(1+.18*math.sin(i*.9))
        ix=np.where(np.abs(xs-p[0])<q+.5)[0]; iz=np.where(np.abs(-xs-p[2])<q+.5)[0]; iy_=np.where(np.abs(ys-p[1])<q+.5)[0]
        if len(ix) and len(iz) and len(iy_): s=np.ix_(iy_,iz,ix); dd=np.sqrt((xs[ix][None,None]-p[0])**2+((-xs[iz])[None,:,None]-p[2])**2+((ys[iy_][:,None,None]-p[1])*1.1)**2); W[s]=np.where(dd<q,0,W[s])
def core(L2):                                  # a point really inside the room: the biggest carved shape
    best=max(((np.linalg.norm(M[:3,:3],axis=0).prod()*max(num(s,'Radius')**3*4,v3(s,'  Size',(0,0,0)).prod(),num(s,'Height')*num(s,'BottomRadius')**2*3),M[:3,3]+[0,max(1.6,0),0]) for p,M,a,c in L2 for t,s in c.items() if t.startswith('TerrainPrimitive_') and num(s,'Mode')==0 and 'Empty' not in t),key=lambda q:q[0]); return best[1]
K={n:core(L2) for n,_,L2 in ROOMS}; nm=[n for n,*_ in spots]; e=np.array([0,-5.2,0])
near=[(e+[-4,0,-1],nm[9]),(e+[2,0,-4.6],nm[8]),(e+[0,0,5.2],nm[4]),(e+[5,0,1],nm[7])]
for a,b in near: tunnel(a,K[b])
for a,b in ((8,1),(8,5),(5,0),(0,6),(9,6),(9,3),(3,4),(4,2),(2,7),(7,1)): tunnel(K[nm[a]],K[nm[b]])
M1=[n for n,*_ in SP1]
tunnel(K[nm[6]],K[M1[0]],2.3); tunnel(K[nm[7]],K[M1[0]],2.3)          # two ways down into the mushroom caves
for a,b in ((0,1),(0,2),(0,3),(0,4),(1,5),(2,5),(3,6),(4,6),(1,7),(4,7)): tunnel(K[M1[a]],K[M1[b]],2.2)
# floors get the material the game puts on top
air1=np.concatenate([W[1:]==0,np.ones_like(W[:1],bool)])
for sl,ins,m in TOPS: cur=W[sl]; W[sl]=np.where(ins&(cur>0)&air1[sl],m,cur)
CAVE=False
W[iy(-HB/2)]=B('minecraft:bedrock[]'.replace('[]',''))
# moss on some cave floors
f=(W[1:-1]>0)&(W[2:]==0); zone=np.zeros_like(f); zone[iy(-34):iy(-4)]=True; mm=noise(P[1:-1]*.13,8)>.3; W[1:-1]=np.where(f&zone&mm&(W[1:-1]!=B('minecraft:bedrock')),B('minecraft:moss_block'),W[1:-1])
ms=W==B('minecraft:moss_block'); air=np.pad(W==0,1); seen=np.zeros_like(ms)
for ax in range(3):
    for d_ in(0,2):
        q=[slice(1,-1)]*3; q[ax]=slice(d_,W.shape[ax]+d_); seen|=air[tuple(q)]
W[ms&~seen]=B('minecraft:stone')
# ---- placed blocks
spec={}
for l in open(J+'godeep_blocks.txt'):
    q=l.rstrip('\n').split('|'); spec[q[0]]=q[6]
for l in open('/home/claude/b/specs.txt'): q=l.rstrip('\n').split('|'); spec[q[1]]=q[3]
raw=open('/home/claude/b/res3/godeep_meshes.bin','rb').read(); MESH={}; p=4
for _ in range(struct.unpack('>i',raw[:4])[0]):
    l=struct.unpack('>H',raw[p:p+2])[0]; n=raw[p+2:p+2+l].decode(); p+=2+l; c,q=struct.unpack('>HH',raw[p:p+4]); p+=4+3*c; cn=struct.unpack('>%di'%q,raw[p:p+4*q]); p+=4*q; k=sum(cn[:c]); MESH[n]=np.frombuffer(raw[p:p+k*40],'>i2').reshape(-1,5)[:,:3].astype(float)/1024; p+=sum(cn)*40
def cloud(n):
    if n in MESH: return MESH[n]
    bs=json.load(open(J+f'assets/yeepmod/blockstates/{n}.json'))['variants']; pts=[]
    for i,c in enumerate(spec[n].split('@')[0].split(';')):
        key=next(k for k in bs if 'facing=south' in k and f'part={i}' in k.split(',') and 'true' not in k); m=json.load(open(J+'assets/yeepmod/models/'+bs[key]['model'].split(':')[1]+'.json'))
        while 'triangles' not in m and 'parent' in m: m=json.load(open(J+'assets/yeepmod/models/'+m['parent'].split(':')[1]+'.json'))
        a=np.array(m.get('triangles',[]),float).reshape(-1,5)[:,:3]
        if len(a): pts.append(a+np.array(list(map(int,c.split(':')[0].split(',')))))
    MESH[n]=np.concatenate(pts); return MESH[n]
src=open('/home/claude/b/conv.py').read(); OLD={m[1].split('/')[-1]:m[0] for m in re.findall(r"'(\w+)':\('([\w./]+)','",src)}
OLD.update({'achievementsBoard':'achievements_board','craftingTable_tier1':'stone_crafting_table','craftingTable_dynamic':'stone_crafting_table','warpBeacon_1x1x2':'warp_beacon','researchTree_main':'research_tree','smartStorage_1x6x3':'smart_storage','rationsBox_bean_closed':'ration_box','rationsBox_bean_open':'ration_box','post_corner_1x1':'wood_post_corner','post_cross_1x1':'wood_post_cross','post_end_1x1':'wood_post_end','furnace_tier1':'sandstone_furnace','furnace_tier2':'dark_furnace','chest_wood_1x1':'wooden_chest'})
for k in '1x1 1x2 1x4 1x8'.split(): OLD['post_'+k]='wood_post_'+k
for n in BL:
    m=re.match(r'wood_(palettePile\w*|plankPile\w*)_(.*)$',n)
    if m: 
        q=n[5:].lower().replace('.','_'); 
        if q in spec: OLD[n]=q
snake=lambda s: re.sub(r'_+','_',re.sub(r'(?<=[a-z0-9])(?=[A-Z])','_',s).replace('.','_').replace('-','_').lower()).strip('_')
def modname(n):
    if n in OLD: return OLD[n]
    q='gd_'+snake(n); return q if q in spec else None
F=[('south',lambda x,z:(x,z)),('west',lambda x,z:(-z,x)),('north',lambda x,z:(-x,-z)),('east',lambda x,z:(z,-x))]
def truth(L,i,D):                              # the object's real points in block space
    root=L[i][0]; n=re.sub(r' ?\(\d+\)$','',root.split('/')[-1]).strip(); ps=[o for o in GP[next(k for k in GP if k.endswith('/'+n))] if o['on'] and GM[o['mesh']]]; sub={p[len(root):]:M for p,M,a,c in L[i:i+400] if p==root or p.startswith(root+'/')}
    # the scene and the prefab share part names: line the two up through any part they have in common
    A=next((sub[k]@np.linalg.inv(o['M']) for o in ps for k in [o['path'][len(o['path'].split('/')[0]):]] if k in sub),None)
    if A is None: return None
    out=[]
    for o in ps: v=GM[o['mesh']]['v'][np.unique(np.concatenate([x.reshape(-1) for x in GM[o['mesh']]['subs']]))]; out.append((np.c_[v,np.ones(len(v))]@(A@o['M']).T)[:,:3])
    v=np.concatenate(out); return np.stack([v[:,0]*2,v[:,1]*2+Y0,-v[:,2]*2],1),A,ps
def put(x,y,z,s,force=True):
    if -R<=x<R and -R<=z<R and -64<=y<320 and (force or W[y+64,z+R,x+R]==0): W[y+64,z+R,x+R]=B(s); return True
def fit(name,T):
    """best facing / upright / position for this block, and how well it matches"""
    C=cloud(name); parts=spec[name].split('@'); flat=[tuple(map(int,q.split(':')[0].split(','))) for q in parts[0].split(';')]; opts=[(False,flat,C)]
    if len(parts)>1:
        U=[tuple(map(int,q.split(':')[0].split(','))) for q in parts[1].split(';')]; k=parts[2]; opts.append((True,U,np.stack([1-C[:,1],C[:,0],C[:,2]],1) if k=='beam' else np.stack([C[:,0],1-C[:,2],C[:,1]],1)))
    elif f'{name}' in TILT: 
        u,k=TILT[name]; U=[tuple(map(int,q.split(':')[0].split(','))) for q in u.split(';')]; dx=0; opts.append((True,U,np.stack([1-C[:,1]+dx,C[:,0],C[:,2]],1)))
    best=None; tl,th,tm=T.min(0),T.max(0),T.mean(0)
    for up,cells,c in opts:
        for f,(fn,sp) in enumerate(F):
            q=c.copy(); a,b=sp(c[:,0]-.5,c[:,2]-.5); q[:,0]=a+.5; q[:,2]=b+.5; l,h=q.min(0),q.max(0); off=np.round(((tl+th)-(l+h))/2); err=np.abs(l+off-tl).max()+np.abs(h+off-th).max()+.7*np.abs(q.mean(0)+off-tm).sum()
            if best is None or err<best[0]-1e-3: best=(err,fn,up,cells,off.astype(int),sp)
    return best
TILT={}
tl_={l.split('|')[0]:l.rstrip('\n').split('|')[1:] for l in open(J+'godeep_tilt.txt')}
for n,s in spec.items():
    if s in tl_ and ('wood_post' in n): TILT[n]=tl_[s]
stat=collections.Counter(); bad=[]
CUBE={'wood':'gd_wood_1x1','stone':'gd_stone_1x1','iron':'gd_iron_1x1','concrete':'gd_concrete_1x1','smoothStone':'gd_smooth_stone_1x1','brick':'gd_brick_1x1','log':'gd_log_1x1'}
GROUND={'minecraft:grass_block[snowy=false]','minecraft:dirt','minecraft:coarse_dirt','minecraft:stone','minecraft:grass_block'}
# which way things really face. Whole-prefab blocks: the game's own rotation. Older single-mesh blocks: compare coloured surfaces.
NEW={x[0] for x in json.load(open('/home/claude/b/reg3.json'))[0]}; FL=[]; turned=collections.Counter(); RES=[]; AG=[]
VW={}; _v=open('view.py').read().split('CUB={')[0].replace("W,pal=pickle.load(open('w.pkl','rb')); ",'').replace('R=126','pass'); exec(_v,VW)
def colored(ps,A):
    o=[]
    for q in ps:
        m=GM[q['mesh']]; t=np.concatenate([x for x in m['subs'] if len(x)]); v=(np.c_[m['v'],np.ones(len(m['v']))]@(A@q['M']).T)[:,:3]; p=v[t]; ar=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1); c=m['col'][t[:,0],:3]; c=np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,1e-9)**(1/2.4)-.055); o.append((p.mean(1)*[2,2,-2]+[0,Y0,0],c,ar))
    return [np.concatenate(x) for x in zip(*o)]
def face(name,b,A,ps):
    from scipy.spatial import cKDTree
    err,fn,up,cells,off,sp=b
    if up: return b
    if name in NEW:
        D_=np.diag([1,1,-1.]); Rm=D_@A[:3,:3]@D_; Rm=Rm/np.linalg.norm(Rm,axis=0)
        if Rm[1,1]<.9: return b
        j=int(np.argmax([sum(np.dot(sp_(*e),(Rm[0]*0+Rm)[[0,2]]@np.array([e[0],0,e[1]])) for e in ((1,0),(0,1))) for _,sp_ in F])); cand=[j]; rule=j; cand=range(4)
    else: cand=range(4); rule=None
    C=[];P=[]
    for i,c in enumerate(cells):
        g=VW['model'](f'yeepmod:{name}['+','.join(f'{k}={v}' for k,v in {'facing':'south','part':i,**({'upright':'false'} if 'upright' in PROPS[name] else {}),**({'open':'false'} if 'open' in PROPS[name] else {})}.items())+']')
        if g and len(g[0]): P.append(g[0].mean(1)+c); C.append(g[1])
    if not P: return b
    P=np.concatenate(P); C=np.concatenate(C); tp,tc,ta=colored(ps,A); tl,th=tp.min(0),tp.max(0); opts_=[]
    for j in cand:
        fn_,sp_=F[j]; q=P.copy(); x,z=sp_(P[:,0]-.5,P[:,2]-.5); q[:,0]=x+.5; q[:,2]=z+.5; mid=((tl+th)-(q.min(0)+q.max(0)))/2; o=np.round(mid); d,_=cKDTree(np.c_[q+mid,C*.7]).query(np.c_[tp,tc*.7]); e=(d*ta).sum()/ta.sum()
        opts_.append((e,fn_,o.astype(int),sp_))
    best=min(opts_,key=lambda q:q[0]) if rule is None else opts_[rule]
    if rule is not None: AG.append((name,round(best[0]-min(o_[0] for o_ in opts_),3),best[1],min(opts_,key=lambda q:q[0])[1],round(max(o_[0] for o_ in opts_)-min(o_[0] for o_ in opts_),3)))
    if best[1]!=fn: turned[name]+=1
    return (err,best[1],up,cells,best[2] if name not in NEW or best[1]!=fn else off,best[3])
def err_big(n,b): return b[0]>=.8 and n.startswith('natural') and len(spec[modname(n)].split(';'))<=10 and ('1x1' in n)
def place(n,L,i):
    name=modname(n)
    if not name: stat['no such block']+=1; bad.append(n); return
    T=truth(L,i,0)
    if T is None: stat['no mesh']+=1; bad.append(n); return
    T,A_,ps_=T; b=fit(name,T); b=face(name,b,A_,ps_); big=re.match(r'(wood|stone|iron|concrete|smoothStone|brick|log)_(slope)?',n)
    if b[0]>1.2 and big and 'slope' not in n and 'post' not in n and 'wall' not in n:      # turned in a way the mod's block can't be: build it from cubes
        l,h=np.round(T.min(0)).astype(int),np.round(T.max(0)).astype(int); h=np.maximum(h,l+1)
        for x in range(l[0],h[0]):
            for y in range(l[1],h[1]):
                for z in range(l[2],h[2]): put(x,y,z,f'yeepmod:{CUBE[big[1]]}[facing=south,part=0]')
        stat['cubes']+=1; return
    if err_big(n,b): c0=T.mean(0); l=T.min(0); b=(1.,b[1],False,[tuple(map(int,q.split(':')[0].split(','))) for q in spec[name].split('@')[0].split(';')],np.array([math.floor(c0[0]),round(l[1]),math.floor(c0[2])]),b[5])
    err,fn,up,cells,off,sp=b; stat['exact' if err<.35 else 'close' if err<1.2 else 'rough']+=1
    if err>=1.2: bad.append((n,round(err,1)))
    if LEAFY(name) or re.search('foliage|bush|flower|fern',name):       # rooted plants stand on the ground instead of leaving a hole in it
        for _ in range(3):
            if pal[W[int(np.clip(off[1]+64,0,383)),int(np.clip(off[2]+R,0,2*R-1)),int(np.clip(off[0]+R,0,2*R-1))]] in GROUND: off=off+[0,1,0]
    props=PROPS[name]
    RES.append((name,n,fn,up,T,cells,off))
    for i,c in enumerate(cells):
        a,z=sp(c[0],c[2]); v={'facing':fn,'part':str(i),**({'upright':str(up).lower()} if 'upright' in props else {}),**({'open':'false'} if 'open' in props else {})}
        put(a+off[0],c[1]+off[1],z+off[2],force=not(LEAFY(name) and (a or z)),s=f'yeepmod:{name}['+','.join(f'{k}={v[k]}' for k in sorted(v))+']')
LEAFY=lambda n: re.search('_tree_|_sapling|mushflat|_sprig',n) is not None
PROPS={}
for n in spec:
    f_=J+f'assets/yeepmod/blockstates/{n}.json'
    if os.path.exists(f_):
        k=next(iter(json.load(open(f_)).get('variants',{'':0}))); PROPS[n]={'part':'part',**{q.split('=')[0]:1 for q in k.split(',') if q}}
def blocks(L,pre='',only=None):
    skip=None; k=0
    for i,(p,M,a,c) in enumerate(L):
        if skip and p.startswith(skip): continue
        if not a or not p.startswith(pre) or re.search('/BlockySkyIsland_[23]',p): continue
        n=re.sub(r' ?\(\d+\)$','',p.split('/')[-1]).strip()
        if n in BL: skip=p+'/'; place(n,L,i); k+=1
    return k
print('hub etc',blocks(G),dict(stat))
for n,_,L2 in ROOMS: blocks(L2)
pickle.dump(RES,open('res.pkl','wb')); print('RULE',len(AG),'clear shapes',sum(a_[4]>.02 for a_ in AG),'disagree',[a_ for a_ in AG if a_[1]>.02]); print('turned',sum(turned.values()),dict(turned)); print('with caves',dict(stat),collections.Counter(map(str,bad)).most_common(12))
# ---- scattered plants the game grows by itself: trees, bushes, flowers and rocks on open ground, away from hub and plots
rg=np.random.default_rng(11); grass=B(MAT[1]); deco=[('gd_natural_tree_oak_1x1x8_0',3),('gd_natural_tree_pine_1x1x8_0',3),('gd_natural_tree_pine_1x1x10_0',2),('gd_natural_tree_oak_1x1x10_0',2),('gd_natural_sprig_oak_1x1x6_0',4),('gd_natural_sprig_pine_1x1x4_0',4),('gd_natural_surface_bush_common_large_2x2_0',6),('gd_natural_surface_bush_common_medium_1x1_0',10),('gd_natural_surface_bush_common_small_1x1_0',14),('gd_natural_rock_1x1_0',6),('gd_natural_rock_1x1_1',6)]+[(f'gd_natural_foliage2_1x1_{i}',26) for i in range(6)]+[(f'gd_natural_surface_flower_sia_{s}_1x1_0',12) for s in('small','medium','large')]
deco=[(n,w) for n,w in deco if n in spec]; wt=np.array([w for _,w in deco],float); cnt=0
def can(name,x,y,z):
    return all((LEAFY(name) and (c[0] or c[2])) or W[y+64+c[1],z+R+c[2],x+R+c[0]]==0 for c in [tuple(map(int,q.split(':')[0].split(','))) for q in spec[name].split('@')[0].split(';')] if 0<=z+R+c[2]<2*R and 0<=x+R+c[0]<2*R)
def drop(name,x,y,z,fc='south'):
    cs=[tuple(map(int,q.split(':')[0].split(','))) for q in spec[name].split('@')[0].split(';')]
    for i,c in enumerate(cs): 
        v={'facing':fc,'part':str(i),**({'upright':'false'} if 'upright' in PROPS[name] else {})}; put(x+c[0],y+c[1],z+c[2],force=not(LEAFY(name) and (c[0] or c[2])),s=f'yeepmod:{name}['+','.join(f'{k}={v[k]}' for k in sorted(v))+']')
for _ in range(3600):
    x,z=rg.integers(-R+3,R-3,2); col=W[:,z+R,x+R]; top=np.where(col>0)[0][-1]; plot=abs(x)<84 and 28<abs(z)<100; hub=math.hypot(x,z)<34
    if col[top]!=grass: continue
    n=deco[rg.choice(len(deco),p=wt/wt.sum())][0]
    if (plot or hub) : continue
    if can(n,x,top-63,z): drop(n,x,top-63,z); cnt+=1
f=(W[:-1]>0)&(W[1:]==0); f[:iy(-35)]=False; f[iy(-4):]=False; cy,cz,cx=np.where(f); cdeco=[('gd_natural_lush_cave_fern_1x1_1',5),('gd_natural_lush_cave_fern_1x1_2',5),('cave_fern',5),('gd_natural_lush_cave_rock_1x1_0',2),('gd_natural_lush_cave_rock_1x1_2',2),('cattail',2),('gd_natural_lush_cave_light_plant_1x1_1',2)]; cdeco=[c for c in cdeco if c[0] in spec]; cw=np.array([w for _,w in cdeco],float); cc=0
for i in rg.choice(len(cy),min(len(cy),1800),replace=False):
    n=cdeco[rg.choice(len(cdeco),p=cw/cw.sum())][0]; x,y,z=cx[i]-R,cy[i]-63,cz[i]-R
    if W[cy[i],cz[i],cx[i]]==B('minecraft:moss_block') or rg.random()<.25:
        if can(n,x,y,z): drop(n,x,y,z); cc+=1
f=(W[:-1]>0)&(W[1:]==0); f[:iy(-HB/2)+1]=False; f[iy(-37):]=False; cy,cz,cx=np.where(f); mc=0
md=[(n,w) for n,w in [('gd_natural_tree_mushroom_3x3x10_0',1),('gd_natural_tree_mushroom_1x1x8_0',3),('gd_natural_mush_cave_mushflat_4x8x4',1),('gd_natural_mush_cave_mushflat_4x4x2',3),('gd_natural_mush_cave_mushflat_3x3x2',5),('gd_natural_mush_cave_round_shroom_1x1_1',10),('gd_natural_mush_cave_round_shroom_1x1_2',7),('gd_natural_mush_cave_pointy_shroom_1x1_1',10),('gd_natural_mush_cave_pointy_shroom_1x1_2',7),('round_shroom',8),('pointy_shroom',8),('gd_natural_sprig_mushroom_1x1x4_0',6),('gd_natural_surface_mushroom_medium_1x1_0',8),('gd_natural_surface_mushroom_small_1x1_0',8),('gd_natural_mushroom_1x1_1',5),('boomshroom',2)] if n in spec]; mw=np.array([w for _,w in md],float)
for i in rg.choice(len(cy),min(len(cy),1500),replace=False):
    if W[cy[i],cz[i],cx[i]]!=B('minecraft:mycelium[snowy=false]') and rg.random()>.3: continue
    n=md[rg.choice(len(md),p=mw/mw.sum())][0]; x,y,z=cx[i]-R,cy[i]-63,cz[i]-R; k=len(spec[n].split(';'))
    if k>30 and (W[cy[i]+1:cy[i]+14,cz[i],cx[i]]>0).any(): continue            # big ones need headroom
    if can(n,x,y,z): drop(n,x,y,z); mc+=1
print('plants',cnt,'in caves',cc,'mushrooms',mc,{pal[k]:int(v) for k,v in zip(*np.unique(W,return_counts=True)) if pal[k].startswith('minecraft')})
np.save('core1.npy',np.array([[k[0]*2,k[1]*2+Y0,-k[2]*2] for k in [K[n] for n in M1+[nm[0],nm[6]]]]))
# ---- plots and islands: display objects using the game's own models, at their exact places (even between blocks) and any size
PLACE=pickle.load(open('/home/claude/b/place.pkl','rb')); F3=np.diag([1.,1.,-1.]); DISP=[]; TEXT=[]; ISLE=['e0269e3811b1cf64da2979c2547e8da0','440717f9bcd2b3b4f9be07c7f91f1d87','f382994d10b2b464dbf698a3ded39df2']
def show(key,name,M,at,far=False):
    """M: the object's matrix in the game; at: the point (blocks) the display itself sits at"""
    s_,o=PLACE[key]; A=F3@M[:3,:3]@F3/s_; T=2*F3@M[:3,3]+[0,Y0,0]-A@np.array(o); DISP.append((name,np.c_[A,T-at],np.array(at,float),far))
seen_m=set()
for p,M,a,c in G:
    if not a: continue
    q=p.split('/')
    if q[-1]=='MarkerVisuals' and 'BasePlotMarker' in q[-2]:
        k='plotMarker_sign' if 'Sign' in q[-2] else 'plotMarker_post'; at=2*F3@M[:3,3]+[0,Y0,0]; h=(k,*at.round(1))
        if h not in seen_m: seen_m.add(h); show(k,'gd_'+snake(k),M,at)
    elif q[-1]=='PlotNumber':
        d=F3@-M[:3,2]; TEXT.append((2*F3@M[:3,3]+[0,Y0,0],round(math.degrees(math.atan2(-d[0],d[2]))%360,1)))
for l in open('/home/claude/w3/ropes.txt'):
    a,b=np.array(eval(l)); d=b-a; n=np.linalg.norm(d); d/=n; M=np.eye(4); M[:3,0]=d*n/.5; M[:3,2]=np.cross(d,[0,1,0]); m_=(a+b)/2; M[:3,3]=[m_[0],0,m_[2]]; show('plotMarker_rope','gd_plot_marker_rope',M,2*F3@m_+[0,Y0,0])
OB,BM=pickle.load(open('/mnt/user-data/uploads/Go Deep/Minecraft mod/work/bg.pkl','rb'))
for n,(o,sz) in pickle.load(open('/home/claude/b/iso.pkl','rb')).items(): at=np.array([.5,330.,.5]); DISP.append((n,np.c_[np.eye(3)*sz,o-at],at,True))
BP=[(int(re.search(r'_(\d+)$',p)[1]),2*F3@M[:3,3]) for p,M,a,c in G if 'BasePlot' in c]; o1=1-min(n for n,_ in BP)
TEXT=sorted({(*t.round(3).tolist(),y,min(BP,key=lambda b:np.hypot(*(b[1]-t)[[0,2]]))[0]+o1) for t,y in TEXT},key=lambda t:t[4])
print('displays',len(DISP),collections.Counter(d[0] for d in DISP),'signs',TEXT)
pickle.dump((DISP,TEXT),open('disp.pkl','wb'))
pickle.dump((W,pal),open('w.pkl','wb')); print('blocks',int((W>0).sum()),'kinds',len(pal))
