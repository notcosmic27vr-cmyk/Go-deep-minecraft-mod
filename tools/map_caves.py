# Simulates a Go Deep world generation: rooms from each layer's own set, joined doorway to doorway, then deposits, pots, plants and lights
# from the rules saved in the caves. Run inside world.py (shares its functions). The game's room weights and planner code are not in its files,
# so which rooms appear and where is drawn at random within the layer bounds the game uses.
CS=pickle.load(open('/mnt/user-data/uploads/Go Deep/Minecraft mod/work/cav.pkl','rb')); GEN=int(os.environ.get('GEN','1'))
def ext(t,s):
    r=num(s,'Radius',1); h=num(s,'Height',1); sz=v3(s,'  Size')/2
    if t=='Box': return -sz,sz
    if t=='Sphere': return np.full(3,-r),np.full(3,r)
    if t=='Hemisphere': return np.array([-r,0,-r]),np.full(3,r)
    if t=='Cylinder': return np.array([-r,-h/2,-r]),np.array([r,h/2,r])
    if t=='Semicylinder': return np.array([-r,0,-h/2]),np.array([r,r,h/2])
    if t=='Torus': a,b=num(s,'MajorRadius'),num(s,'TubeRadius'); return np.array([-a-b,-b,-a-b]),np.array([a+b,b,a+b])
    if t=='TruncatedCone': q=max(num(s,'BottomRadius'),num(s,'TopRadius')); p=num(s,'Pivot',.5); return np.array([-q,-p*h,-q]),np.array([q,(1-p)*h,q])
def erase_box(L):
    lo,hi=np.full(3,1e9),np.full(3,-1e9)
    for p,M,a,c in L:
        for t,s in c.items():
            if a and t.startswith('TerrainPrimitive_') and num(s,'Mode')==0 and 'deposit' not in p:
                e=ext(t[17:],s)
                if e is None: continue
                q=np.array([[x,y,z] for x in(e[0][0],e[1][0]) for y in(e[0][1],e[1][1]) for z in(e[0][2],e[1][2])])@M[:3,:3].T+M[:3,3]; lo=np.minimum(lo,q.min(0)); hi=np.maximum(hi,q.max(0))
    return lo,hi
def yaw(k): c,s=[(1,0),(0,1),(-1,0),(0,-1)][k]; Q=np.eye(4); Q[0,0]=Q[2,2]=c; Q[0,2]=s; Q[2,0]=-s; return Q
class Room:
    def __init__(r,n,k,L=None):
        r.n=n; r.L=L or CS[n]; M0=np.eye(4); M0[:3,3]=-r.L[0][1][:3,3]; r.T0=yaw(k)@M0; r.L=[(p,r.T0@M,a,c) for p,M,a,c in r.L]; r.lo,r.hi=erase_box(r.L); r.off=np.zeros(3)
        r.sock=[]
        for p,M,a,c in r.L:
            s=c.get('TerrainCavernConnectionSocket')
            if a and s and num(s,'EntranceType')==0: f=M[:3,2]/np.linalg.norm(M[:3,2]); r.sock.append((M[:3,3],f,num(s,'Depth'),int(num(s,'Flags'))))
    def move(r,o): r.off=np.round(np.array(o)*2)/2
    def box(r,g=0): return r.lo+r.off-g,r.hi+r.off+g
    def final(r): T=np.eye(4); T[:3,3]=r.off; return [(p,T@M,a,c) for p,M,a,c in r.L]
def layout(names,ylo,yhi,rng,busy=()):
    """rooms at random places and quarter turns inside the layer, never touching each other"""
    for _ in range(400):
        out=[]; ok=True
        for n in names:
            for _t in range(500):
                r=Room.__new__(Room); k=int(rng.integers(4)); r.__dict__.update(ROOMC[n,k].__dict__); L=59.5
                a=np.array([-L,ylo,-L])-r.lo; b=np.array([L,yhi,L])-r.hi
                if (b<a).any(): b[1]=max(a[1],b[1]); 
                if (b[[0,2]]<a[[0,2]]).any(): continue
                r.move(a+(b-a)*np.array([rng.random(),rng.random()**1.6,rng.random()])); l,h=r.box(1.25)
                if all((l>=q[1]).any() or (h<=q[0]).any() for q in [x.box(1.25) for x in out]+list(busy)): out.append(r); break
            else: ok=False; break
        if ok: return out
    raise SystemExit('no room for '+str(names))
def bez(P,p1,p2,Q,n): t=np.linspace(0,1,n)[:,None]; return (1-t)**3*P+3*(1-t)**2*t*p1+3*(1-t)*t*t*p2+t**3*Q
def path(a,b):
    P=a[0]+a[1]*a[2]*.8; Q=b[0]+b[1]*b[2]*.8; sp=np.hypot(*(Q-P)[[0,2]]); return bez(P,P+a[1]*sp/3,Q+b[1]*sp/3,Q,max(8,int(np.linalg.norm(Q-P)/.35)))
def cost(a,b,ra,rb,rooms):
    c=path(a,b); d=np.diff(c,axis=0); hz=np.hypot(d[:,0],d[:,2]); L=np.linalg.norm(d,axis=1).sum(); slope=np.abs(d[:,1])/np.maximum(hz,1e-3); bad=0
    bad+=(np.abs(c[:,[0,2]])>60.5).any(1).sum()*3
    for r in rooms:
        if r is ra or r is rb: continue
        l,h=r.box(1.5); bad+=((c>l)&(c<h)).all(1).sum()*2
    if a[3]==1 and b[3]==1 or a[3]==2 and b[3]==2: bad+=30
    return L+60*max(0,np.percentile(slope,85)-.75)+bad*1.5,bad
def connect(rooms,extra,links=()):
    """fewest tunnels that join everything, plus a few loops"""
    S_=[[(p+r.off,f,d,fl) for p,f,d,fl in r.sock] for r in rooms]; E=[]
    for i in range(len(rooms)):
        for j in range(i):
            for x,a in enumerate(S_[i]):
                for y,b in enumerate(S_[j]):
                    if np.linalg.norm(a[0]-b[0])<62: E.append((*cost(a,b,rooms[i],rooms[j],rooms),i,j,x,y))
    E.sort(key=lambda e:e[0]); g=list(range(len(rooms))); used=set(); out=[]; tot=0
    def f(i):
        while g[i]!=i: i=g[i]
        return i
    for lim in (1,3):                                             # a doorway is shared only if there is no other way
        for c,bad,i,j,x,y in E:
            if f(i)!=f(j) and sum((i,x)==u for u in used_l)<lim and sum((j,y)==u for u in used_l)<lim: g[f(i)]=f(j); used_l.extend([(i,x),(j,y)]); out.append((i,j,S_[i][x],S_[j][y],bad)); tot+=c
    for c,bad,i,j,x,y in E:
        if extra and not bad and c<32 and (i,x) not in used_l and (j,y) not in used_l and not any({i,j}=={o[0],o[1]} for o in out): used_l.extend([(i,x),(j,y)]); out.append((i,j,S_[i][x],S_[j][y],bad)); extra-=1
    joined=len({f(i) for i in range(len(rooms))})==1; return out,tot+(0 if joined else 1e6)
used_l=[]
def carve(c,prof,seed):
    """tunnel along c: width and height wander between the tunnel's limits; flat floor, round roof"""
    w0,w1,h0,h1,fr,pf,pa,mul=prof; r_=np.random.default_rng(seed); n=len(c); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))]; ph=r_.random(8)*50
    wob=lambda f,k:np.sin(s*f*2*np.pi+ph[k])*.6+np.sin(s*f*4.7+ph[k+1])*.4; e=np.clip(np.minimum(s,s[-1]-s)/4,0,1); tg=np.gradient(c,axis=0); tg/=np.linalg.norm(tg,axis=1)[:,None]; sd=np.stack([tg[:,2],0*s,-tg[:,0]],1)
    c=c+sd*(wob(pf*.25,0)*pa*mul[0]*.25*e)[:,None]; c[:,1]+=wob(pf*.25,2)*pa*mul[1]*.25*e
    W_=np.where(1,(w0+w1)/2+(w1-w0)/2*wob(fr*.5,4),0)/2; H_=(h0+h1)/2+(h1-h0)/2*wob(fr*.5,6); W_=np.maximum(1.05,W_*e+2*(1-e)); H_=np.maximum(1.6,H_*e+2.8*(1-e)); fl=[]
    for q,w,h in zip(c,W_,H_):
        ix=np.where(np.abs(xs-q[0])<w+.3)[0]; iz=np.where(np.abs(-xs-q[2])<w+.3)[0]; iy_=np.where((ys>q[1]-.05)&(ys<q[1]+h))[0]
        if not(len(ix) and len(iz) and len(iy_)): continue
        sl=np.ix_(iy_,iz,ix); d2=((xs[ix][None,None]-q[0])**2+((-xs[iz])[None,:,None]-q[2])**2)/w**2; hh=((ys[iy_][:,None,None]-q[1])/h)**2; I=np.broadcast_to(d2**1.2+hh**1.2<1,(len(iy_),len(iz),len(ix))); W[sl]=np.where(I,0,W[sl]); fl.append((sl,I))
    return c,s,fl
B0=['BearArena2','cavern_b0_treasure_parkour','cavern_b0_treasure_frogSwamp','cavern_b0_treasure_keyPuzzle']
rg0=np.random.default_rng(GEN); pick=lambda pat,n: list(rg0.choice(sorted(k for k in CS if re.match(pat,k)),n,replace=False))
B0+=pick('cavern_b0_lg_centerPOI',2)+pick(r'cavern_b0_lg_(complex_[0-5]|simple)',1)+pick('cavern_b0_md',3)+pick('cavern_b0_sm',3)
B1=['cavern_b1_treasure_sharkArena','cavern_b1_treasure_keycard','cavern_b1_treasure_squid','cavern_b1_entrance','cavern_b1_exit']+pick('cavern_b1_md',2)+pick('cavern_b1_sm',2)
ROOMC={(n,k):Room(n,k) for n in B0+B1 for k in range(4)}
hub=Room.__new__(Room); hub.n='hub'; hub.L=[]; hub.lo,hub.hi=np.array([-9.,-7.5,-9.]),np.array([9.,1.,9.]); hub.off=np.zeros(3)
hub.sock=[(M[:3,3]+[0,.05,0],M[:3,2]/np.linalg.norm(M[:3,2]),5.,3) for p,M,a,c in G if a and re.search('/cavern_entrance/tunnel exit',p)]; print('hub exits',[(q[0].round(1).tolist(),q[1].round(1).tolist()) for q in hub.sock])
best=None
for a in range(int(os.environ.get('TRIES','60'))):                 # like the game's planner: many tries, keep the best layout
    r_=np.random.default_rng([GEN,a]); 
    try: R0=layout(B0,-37.5,-4.5,r_,[hub.box(1.5)]); R1=layout(B1,-79,-37.5,r_,[x.box(1.) for x in R0])
    except SystemExit: continue
    used_l=[]; T0,c0=connect([hub]+R0,3); used_l=[]; T1,c1=connect(R1,2)
    ent=next(r for r in R1 if r.n.endswith('entrance')); used_l=[]; u0={id(t[2][0]) for t in T0}
    link=min(((*cost((p+x.off,f,d,fl),(q+ent.off,g,e,gl),x,ent,R0+R1),x,(p+x.off,f,d,fl),(q+ent.off,g,e,gl)) for x in R0 for p,f,d,fl in x.sock for q,g,e,gl in ent.sock),key=lambda z:z[0])
    tot=c0+c1+link[0]
    if best is None or tot<best[0]: best=(tot,R0,R1,T0,T1,link,a)
tot,R0,R1,T0,T1,link,a=best; print('layout: score',round(tot),'attempt',a,'rooms',len(R0),'+',len(R1),'tunnels',len(T0),'+',len(T1),'+1','crossings',sum(t[4]>0 for t in T0+T1)+(link[1]>0))
ROOMS=[]; before0=W.copy()
for r in R0+R1:
    L2=r.final(); b4=W.copy(); prims(L2,mush if '_b1_' in r.n else cave); ROOMS.append((r.n,(r.lo+r.hi)/2+r.off,L2)); q=(np.array([1,1,-1])*(L2[0][1][:3,3])*2+[0,Y0,0]).round().astype(int).tolist(); print(' ',r.n,'at',q,'dug',int(((b4>0)&(W==0)).sum()))
P0=(4,6,2,5,.08,.35,4,(1,.2)); P1=(1,8,1.5,5,.25,.12,1,(3,3)); TUN=[]
for i,(t,p,b) in enumerate([(t,P0,0) for t in T0]+[(t,P1,1) for t in T1]+[((0,0,link[3],link[4],0),P0,0)]):
    for s_ in t[2:4]:                                              # doorways
        for q in np.linspace(0,s_[2],max(2,int(s_[2]/.4))): carve(np.stack([s_[0]+s_[1]*q,s_[0]+s_[1]*(q+.2)]),(4,4,3.4,3.4,0,0,0,(0,0)),0)
    c,s,fl=carve(path(t[2],t[3]),p,[GEN,i]); TUN.append((c,s,fl,b))
# the ground above is protected, the hub's own entrance stays open, and nothing breaks out of the sides
dpt=-(P[...,1]); r2=np.hypot(P[...,0],P[...,2]); keep=(dpt>0)&(dpt<3)&(r2>9); W=np.where(keep,before0,W)
e_=np.zeros_like(W[0],bool); e_[:3]=e_[-3:]=True; e_[:,:3]=e_[:,-3:]=True; side=e_[None]&(P[...,1]<-1)&(P[...,1]>-HB/2); W=np.where(side&(W==0),before0,W)
air1=np.concatenate([W[1:]==0,np.ones_like(W[:1],bool)])
for sl,ins,m in TOPS: cur=W[sl]; W[sl]=np.where(ins&(cur>0)&air1[sl],m,cur)
cov=noise(P*.3,5)*.5+.5
for c,s,fl,b in TUN:
    for sl,I in fl:
        dn=(np.maximum(sl[0]-1,0),sl[1],sl[2]); cur=W[dn]; W[dn]=np.where(I&(cur>0)&(W[sl]==0)&((cov[dn]<.62) if not b else True),B('minecraft:mycelium[snowy=false]') if b else B('minecraft:moss_block'),cur)
# ---- ore deposits: a lump of ground with a few ore blocks in it; each ore has a fixed amount per world
BUD=dict(copper=32,sand=16,iron=32,clay=32,sulfur=16,lead=16,coal=3); LUMP={'sand':'minecraft:sandstone','clay':'minecraft:clay'}; DEP=[]; rd=np.random.default_rng([GEN,7])
for n,_,L in ROOMS:
    cur=None
    for p,M,a,c in L:
        if 'TerrainDepositGroup' in c: cur=[]; DEP.append((n,cur))
        elif 'TerrainDeposit' in c and cur is None or ('TerrainDeposit' in c and 'deposit_group' not in p): cur=[]; DEP.append((n,cur))
        if 'TerrainDeposit' in c: s=c['TerrainDeposit']; cur.append([re.search(r'natural_ore_1x1_(\w+)',s)[1],int(num(s,'MinBlocks')),int(num(s,'MaxBlocks')),None])
        elif 'deposit_' in p and cur:
            t=next((t for t in c if t.startswith('TerrainPrimitive_') and 'Empty' not in t),None)
            if t and cur[-1][3] is None: cur[-1][3]=(t[17:],c[t],M)
rd.shuffle(DEP); left=dict(BUD); ORE=collections.Counter(); nb6=[(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]
for n,opt in DEP:
    opt=[o for o in opt if left[o[0]]>0 and o[3]]
    if not opt: continue
    o=max(opt,key=lambda o:left[o[0]]/BUD[o[0]]+rd.random()*.4); k=min(left[o[0]],int(rd.integers(o[1],o[2]+1))); t,s,M=o[3]; deep_='_b1_' in n; m=B(LUMP.get(o[0],'minecraft:deepslate[axis=y]' if deep_ else 'minecraft:stone')); W0=W.copy()
    shape(t,re.sub(r'PrimaryMaterial: \d+','PrimaryMaterial: 99',s),M,lambda q:m); c0=M[:3,3]*[2,2,-2]+[0,Y0,0]; C=np.argwhere(W!=W0)
    if len(C)<4: a_=np.array([c0[1]+64,c0[2]+R,c0[0]+R]); g=np.stack(np.meshgrid(*[np.arange(int(v)-4,int(v)+5) for v in a_],indexing='ij'),-1).reshape(-1,3); g=g[((g>=1)&(g<np.array(W.shape)-1)).all(1)]; C=g[W[g[:,0],g[:,1],g[:,2]]>0]
    ex=[q for q in C if W[tuple(q)]>0 and any(W[tuple(np.clip(q+d,0,np.array(W.shape)-1))]==0 for d in nb6)]
    if not ex: continue
    ex=np.array(ex); up=ex[rd.integers(len(ex))]; ex=ex[np.argsort(np.linalg.norm(ex-up,axis=1))][:k]
    for y,z,x in ex: W[y,z,x]=B(f"yeepmod:{o[0]}_chunk[facing={['north','south','east','west'][rd.integers(4)]},part=0]" if 'facing' in str(next((k_ for k_ in json.load(open(J+f'assets/yeepmod/blockstates/{o[0]}_chunk.json'))['variants']),'')) else f'yeepmod:{o[0]}_chunk')
    left[o[0]]-=len(ex); ORE[o[0]]+=len(ex)
print('ore blocks',dict(ORE),'deposits',len(DEP))
CAVE=False
def grow():
    """pots, plants and lights by the caves' own brushes"""
    rb=np.random.default_rng([GEN,9]); done=collections.Counter(); miss=collections.Counter(); pots=[]; allb=[]
    for n,_,L in ROOMS:
        for p,M,a,c in L:
            s=c.get('TerrainBlockBrush_Sphere')
            if s and a:
                op=[(k,int(x),int(y),int(pd),float(ch),float(a0),float(a1)) for k,x,y,pd,ch,a0,a1 in re.findall(r'- key: (\w+)\s+MinCount: (\d+)\s+MaxCount: (\d+)\s+BlockPadding: (\d+)\s+Chance: ([\d.]+)\s+MinAngleFromUp: ([\d.-]+)\s+MaxAngleFromUp: ([\d.]+)',s)]
                (pots if 'key: pot_' in s[:60] else allb).append((p,M,num(c.get('TerrainPrimitive_Sphere',''),'Radius',2) if 'TerrainPrimitive_Sphere' in c else 2.,op,int(num(s,'BlockCount',4)),num(s,'MaxAngleFromUp'),num(s,'SpawnChance',1)))
    rb.shuffle(pots); lp=41
    occ=np.zeros(W.shape,bool)
    def spots(M,r):
        c=M[:3,3]*[2,2,-2]+[0,Y0,0]; e=np.linalg.norm(M[:3,:3],axis=0).max()*r*2+1; l=np.maximum(1,np.floor([c[1]-e+64,c[2]-e+R,c[0]-e+R]).astype(int)); h=np.minimum(np.array(W.shape)-2,np.ceil([c[1]+e+64,c[2]+e+R,c[0]+e+R]).astype(int))
        if (h<=l).any(): return []
        q=np.argwhere(gnd[np.minimum(W[l[0]:h[0],l[1]:h[1],l[2]:h[2]],len(gnd)-1)]&(W[l[0]+1:h[0]+1,l[1]:h[1],l[2]:h[2]]==0))+l
        if not len(q): return []
        g=np.stack([(q[:,2]-R+.5)/2,(q[:,0]-64-Y0+1)/2,-(q[:,1]-R+.5)/2],1); g=(g-M[:3,3])@np.linalg.inv(M[:3,:3]).T; return q[np.linalg.norm(g,axis=1)<=r*1.05]
    def put1(k,q,pad):
        nm=modname(k); 
        if not nm or nm not in spec: miss[k]+=1; return False
        y,z,x=q; l=pad*1
        if occ[y+1,max(0,z-l):z+l+1,max(0,x-l):x+l+1].any(): return False
        cs=[tuple(map(int,c.split(':')[0].split(','))) for c in spec[nm].split('@')[0].split(';')]
        if len(cs)>30 and (W[y+1:y+13,z,x]>0).any(): return False
        X,Y,Z=x-R,y-63,z-R
        if not can(nm,X,Y,Z): return False
        drop(nm,X,Y,Z,['north','south','east','west'][rb.integers(4)] if len(cs)==1 else 'south'); occ[y+1,z,x]=True; done[nm]+=1; return True
    def brush(b,N):
        p,M,r,op,_,_,_=b; q=spots(M,r); n=0
        if not len(q): return 0
        q=q[rb.permutation(len(q))]; want=[o[0] for o in op for _ in range(o[1])]; cnt=collections.Counter(); w=np.array([o[4] for o in op]); i=0
        for s_ in q[:N*25]:
            if n>=N: break
            if want: o=next(o for o in op if o[0]==want[0])
            else:
                ok=np.array([o[2]==0 or cnt[o[0]]<o[2] for o in op])*w
                if not ok.sum(): break
                o=op[rb.choice(len(op),p=ok/ok.sum())]
            if put1(o[0],s_,o[3]): n+=1; cnt[o[0]]+=1; want=want[1:] if want else want
        return n
    gnd=np.array([x.startswith('minecraft:') and x not in('minecraft:air','minecraft:bedrock') for x in pal]+[False])
    for i,b in enumerate(pots):
        if lp<=0: break
        lp-=brush(b,min(lp,int(rb.integers(1,9))))
    for b in allb: brush(b,b[4])
    for c,s,fl,b in TUN:
        key='tunnel_b1_squiggly' if b else 'tunnel_b0_simple'; t=CS[key][0][3]['TerrainBlockBrush_Tunnel']; op=[(k,int(x),int(y),int(pd),float(ch),0,0) for k,x,y,pd,ch in re.findall(r'- key: (\w+)\s+MinCount: (\d+)\s+MaxCount: (\d+)\s+BlockPadding: (\d+)\s+Chance: ([\d.]+)',t)]
        for _ in range(int(s[-1]*.25)): M=np.eye(4); M[:3,3]=c[rb.integers(len(c)//8,len(c)-len(c)//8)]; brush(('',M,1.6,op,1,45,1),1)
    lights=0
    for n,_,L in ROOMS:
        for p,M,a,c in L:
            if 'YeepLight' in c and a:
                q=(M[:3,3]*[2,2,-2]+[0,Y0,0]); y,z,x=int(np.floor(q[1]))+64,int(np.floor(q[2]))+R,int(np.floor(q[0]))+R
                if 0<=z<2*R and 0<=x<2*R and 0<y<384 and W[y,z,x]==0: W[y,z,x]=B(f"minecraft:light[level={int(np.clip(round(6+num(c['YeepLight'],'intensity')*6),7,14))},waterlogged=false]"); lights+=1
    print('pots',41-lp,'grown',sum(done.values()),dict(done.most_common(30)),'lights',lights,'missing',dict(miss))
