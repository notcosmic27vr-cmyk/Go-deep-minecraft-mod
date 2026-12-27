# Every Go Deep and Yeeps block, built from the whole prefab (all its parts, real materials) rather than single meshes.
import pickle,json,os,re,math,shutil,hashlib,collections,sys,numpy as np,cv2
src=open('conv.py').read(); exec('def disp('+src.split("def disp(")[1].split("reg=[]")[0])
exec('def boxes('+open('yeeps.py').read().split('def boxes(')[1].split('def split(')[0])
XD='/home/claude/x/'; OUT='/home/claude/b/res3'; shutil.rmtree(OUT,ignore_errors=True); A=OUT+'/assets/yeepmod/'
for d in ['textures/block','models/block','blockstates','items']: os.makedirs(A+d)
import struct; BIN=[]; INDEX=[]
os.makedirs(OUT+'/data/yeepmod/loot_table/blocks')
D=lambda o,p: json.dump(o,open(A+p,'w'),separators=(',',':'))
srgb=lambda c: np.where(c<=.0031308,c*12.92,1.055*np.power(np.maximum(c,1e-9),1/2.4)-.055)*255
def slices(f):
    im=cv2.imread('/home/claude/w/'+f,cv2.IMREAD_UNCHANGED)
    if im.shape[2]==3: im=np.dstack([im,np.full(im.shape[:2],255,'u1')])
    return im[...,[2,1,0,3]].reshape(-1,256,256,4)
OP,TR=slices('Atlas_Opaque.png'),slices('Atlas_TransparentClip.png'); TEX={}
def ytex(p):
    if p not in TEX:
        im=cv2.imread(XD+p,cv2.IMREAD_UNCHANGED)
        if im.ndim==2: im=np.dstack([im]*3)
        if im.shape[2]==3: im=np.dstack([im,np.full(im.shape[:2],255,im.dtype)])
        h=max(im.shape[:2]); im=im if im.dtype=='u1' else (im/257).astype('u1'); im=cv2.resize(im,(256,256),interpolation=cv2.INTER_AREA) if im.shape[:2]!=(256,256) else im
        TEX[p]=im[...,[2,1,0,3]]
    return TEX[p]
rgbf=lambda s:[min(1,float(x)) for x in re.findall(r'[rgb]: ([\d.eE+-]+)',s)][:3]
# --------------------------------------------------------------- triangles with material keys
def cut(P,ax,lo):                       # split polygons (k,5) at every integer of coordinate ax
    out=[]
    for p in P:
        a,b=math.floor(p[:,ax].min()+1e-4),math.ceil(p[:,ax].max()-1e-4)
        if b-a<=1: out.append(p); continue
        for i in range(a,b):
            q=p
            for s,k in ((1,i),(-1,i+1)):
                d=(q[:,ax]-k)*s; r=[]
                for j in range(len(q)):
                    e,f=d[j-1],d[j]
                    if (e>1e-6 and f<-1e-6) or (e<-1e-6 and f>1e-6): r.append(q[j-1]+(q[j]-q[j-1])*(e/(e-f)))
                    if f>=-1e-6: r.append(q[j])
                q=np.array(r)
                if len(q)<3: break
            if len(q)>=3: out.append(q)
    return out
def prefab(g,ps,open_=None):
    """-> list of (key, polygon Nx3 blocks, uv Nx2). key = ('c',rgb) or ('t',game,name/slice,rgb)"""
    P,M,X=G[g]; R=np.linalg.inv(ROOT[g](ps)); res=[]
    for o in ps:
        if not o['on'] or M[o['mesh']] is None: continue
        m=M[o['mesh']]; T=R@o['M']
        if open_: T=open_(o,T,m)
        v=(np.c_[m['v'],np.ones(len(m['v']))]@T.T)[:,:3]*[2,2,-2]; flip=np.linalg.det(T[:3,:3])<0
        for s,a in zip(m['subs'],o['mats']+[o['mats'][-1]]*9):
            x=X.get(a)
            if x is None or not len(s) or not re.search('Organic|Lit.shader|Unlit.shader',x['shader']) or 'Blocker' in x['name']: continue
            t=s if flip else s[:,::-1]; col=m['col']; uv=m['uv'] if m['uv'] is not None else np.zeros((len(v),2)); tri=float(x['fl'].get('_UseTriplanar',0))
            if g=='y' and col is not None and not float(x['fl'].get('_UseVertexColors',0)):      # paintable part: one paint colour, not leftovers
                W={tuple(q_) for q_ in (col[t[:,0]][:,:3]*255).round().astype(int).tolist()}
                if len(W)>3:
                    z=np.array(rgbf(x['col'].get('_Color','r: 1 g: 1 b: 1'))); col=col.copy(); col[np.unique(t),:3]=np.where(z<=.04045,z/12.92,((z+.055)/1.055)**2.4)      # the game's default paint
            faces_=[]; i=0; t=t.tolist()
            while i<len(t):
                a=t[i]; b=t[i+1] if i+1<len(t) else None; q=None
                if b:
                    sh=[z for z in a if z in b]
                    if len(sh)==2 and (a.index(sh[1])-a.index(sh[0]))%3!=(b.index(sh[1])-b.index(sh[0]))%3:      # same side only: never join a card's front to its back
                        o1=[z for z in a if z not in sh][0]; o2=[z for z in b if z not in sh][0]; k=a.index(o1); cand=[o1,a[(k+1)%3],o2,a[(k+2)%3]]; pv=v[cand]; e=np.roll(pv,-1,0)-pv; cr=np.cross(e,np.roll(e,-1,0)); L=np.linalg.norm(cr,axis=1)
                        if L.min()>1e-7 and ((cr/L[:,None])@(cr[0]/L[0])).min()>.9995:
                            u=uv[cand]; M_=np.c_[pv[1]-pv[0],pv[3]-pv[0]]; ab=np.linalg.lstsq(M_,pv[2]-pv[0],rcond=None)[0]
                            if np.abs(u[0]+ab[0]*(u[1]-u[0])+ab[1]*(u[3]-u[0])-u[2]).max()<2e-3 or (col is not None and g=='y' and not x['tex']): q=cand
                if q: faces_.append(q); i+=2
                else: faces_.append(a); i+=1
            for f in faces_:
                if g=='gd':
                    c=(col[f[0]]*255).round().astype(int); tr='Transparent' in x['name']; at=TR if tr else OP; k=min(c[3],len(at)-1); rgb=tuple(srgb(c[:3]/255).round().astype(int))
                    key=('c',rgb) if not tr and at[k][...,:3].std()<1 else ('t','T' if tr else 'O',int(k),rgb); sc=.5
                elif x['name']=='GlobalColorPalette.mat':
                    im=ytex('global-color-palette.png'); q=uv[f].mean(0)%1; key=('c',tuple(int(z) for z in im[min(255,int((1-q[1])*256)),min(255,int(q[0]*256)),:3]))
                else:
                    tx=x['tex'].get('_MainTex'); base=rgbf(x['col'].get('_Color','r: 1 g: 1 b: 1')); em=rgbf(x['col'].get('_Emission','r: 0 g: 0 b: 0')); sc=float(re.search(r'x: ([\d.]+)',tx[1])[1]) if tx else 1
                    if tx and float(x['fl'].get('_SampleTexture',0)): key=('t','Y',tx[0].split('/')[-1],tuple(int(round(z*255)) for z in base))
                    elif col is not None and (float(x['fl'].get('_UseVertexColors',0)) or re.search('_0.mat|stuffed|machine',x['name'])): key=('c',tuple(srgb(col[f[0]][:3]).clip(0,255).round().astype(int)))
                    else: key=('c',tuple(int(round(min(1,z+e)*255)) for z,e in zip(base,em)))
                p=v[f]
                if key[0]=='c': u=np.zeros((len(p),2))
                elif tri:
                    n=np.abs(np.cross(p[1]-p[0],p[2]-p[0])); a_=n.argmax(); w=(p-LO)/2*sc
                    u=np.stack([w[:,2],w[:,1]],1) if a_==0 else np.stack([w[:,0],w[:,2]],1) if a_==1 else np.stack([w[:,0],w[:,1]],1)
                else: u=uv[f]*(1 if g=='gd' else sc)
                res.append((key,p,u))
    return res
LO=0
ROOT={'gd':lambda ps:ps[0]['R'],'y':lambda ps:ps[0]['R']}
G={'gd':pickle.load(open(XD+'gd.pkl','rb')),'y':pickle.load(open(XD+'y.pkl','rb'))}
# plants use the game's own lighter model where the closest-up one is heavy
LP,LM=pickle.load(open('/mnt/user-data/uploads/Go Deep/Minecraft mod/work/lod.pkl','rb')); tris=lambda ps,M:sum(sum(len(s) for s in M[o['mesh']]['subs']) for o in ps if o['on'] and M.get(o['mesh'])); P,M,_=G['gd']; lite=0
for k in list(P):
    n=k.split('/')[-1]
    if (n,1) in LP and tris(P[k],M)>500:
        L=2 if re.search('_tree_(oak|pine)|_sprig_oak',n) else 1
        if not 0<tris(LP[n,L],LM)<.8*tris(P[k],M): continue
        P[k]=LP[n,L]+([o for o in P[k] if L==2 and o['on'] and o['path'].split('/')[-1]=='stump' and not any(z['path']==o['path'] and z['on'] for z in LP[n,L])]); M.update({o['mesh']:LM[o['mesh']] for o in LP[n,L]}); lite+=1
print('lighter plants',lite)
for P,_,_ in G.values():
    for ps in P.values():           # the prefab's own root position doesn't matter; its turn might
        for o in ps: o['R']=np.eye(4)
        r=[o for o in ps if '/' not in o['path']]; t=(r or ps)[0]['M'][:3,3] if ps else 0
        for o in ps: o['R']=np.eye(4); o['R'][:3,3]=t
# --------------------------------------------------------------- textures: one sheet per set of materials, shared
flat={}; sheets={}
def sheet(keys):
    ts=sorted((k for k in keys if k[0]=='t'),key=str); cs=sorted(k for k in keys if k[0]=='c')
    if not ts:
        for k in cs: flat.setdefault(k,len(flat))
        return 'all_flat',None
    kk=(tuple(ts),tuple(cs) if len(ts)<1e9 else ())
    if kk not in sheets: sheets[kk]='sheet_%d'%len(sheets)
    n=len(ts)+(1 if cs else 0); side=1 if n==1 else 2 if n<=4 else 4 if n<=16 else 8
    return sheets[kk],(ts,cs,side)
def place(key,uv,info):
    if info is None: i=flat[key]; return np.tile([((i%32)+.5)/32,((i//32)+.5)/32],(len(uv),1))
    ts,cs,side=info
    if key[0]=='c':
        i=len(ts); j=cs.index(key); return np.tile([(i%side+(j%8+.5)/8)/side,(i//side+(j//8+.5)/8)/side],(len(uv),1))
    i=ts.index(key); b=np.floor(uv.mean(0)); q=np.clip(uv-b,.004,.996); q[:,1]=1-q[:,1]
    return (q+[i%side,i//side])/side
def tile(k,n):
    _,s,t,rgb=k; im={'O':OP,'T':TR}[s][t] if s!='Y' else ytex(t); a=im[...,3]; c=im[...,:3].astype('f4'); 
    if s=='O': c=c/max(c.mean(),215.)*np.array(rgb)
    else: c=c/255*np.array(rgb)
    alpha=np.where(a>127,255,0) if s=='T' or (a.min()<128 and a.max()>127) else np.full_like(a,255)
    if alpha.min()==0 and alpha.max(): c[alpha==0]=c[alpha>0].mean(0)      # no dark fringes
    return cv2.resize(np.dstack([c.clip(0,255),alpha]).astype('u1'),(n,n),interpolation=cv2.INTER_AREA)
def write_sheets():
    for (ts,cs),name in sheets.items():
        n=len(ts)+(1 if cs else 0); side=1 if n==1 else 2 if n<=4 else 4 if n<=16 else 8; T=256 if side==1 else 512; c=T//side
        im=np.zeros((T,T,4),'u1'); im[...,3]=255
        for i,k in enumerate(ts): im[i//side*c:i//side*c+c,i%side*c:i%side*c+c]=tile(k,c)
        if cs:
            i=len(ts); g=c/8
            for j in range(64): im[int(i//side*c+j//8*g):int(i//side*c+(j//8+1)*g),int(i%side*c+j%8*g):int(i%side*c+(j%8+1)*g),:3]=cs[min(j,len(cs)-1)][1]
        cv2.imwrite(A+f'textures/block/{name}.png',im[...,[2,1,0,3]])
    im=np.zeros((512,512,4),'u1'); im[...,3]=255
    for (_,c),i in flat.items(): im[i//32*16:i//32*16+16,i%32*16:i%32*16+16,:3]=c
    cv2.imwrite(A+'textures/block/all_flat.png',im[...,[2,1,0,3]])
# --------------------------------------------------------------- which blocks, names
have_gd=set(re.findall(r"\('([\w./]+)','",src)); have_gd={x.split('/')[-1] for x in have_gd}|{'natural_ore_1x1_'+o for o in 'clay coal copper iron lead sand sulfur'.split()}
have_gd|=set('achievementsBoard craftingTable_tier1 craftingTable_dynamic furnace_tier1 furnace_tier2 warpBeacon_1x1x2 researchTree_main smartStorage_1x6x3 smartStorageInput_1x1x2 smartStorageDispenser_1x1x2 chest_wood_1x1 chest_wood_1x2 chest_bronze_1x2x2 rationsBox_bean_closed rationsBox_bean_open post_1x1 post_1x2 post_1x4 post_1x8 post_corner_1x1 post_cross_1x1 post_end_1x1 crop_wheat_seeds crop_wheat_sprouts crop_wheat_grown farmland_1x1 dirt_1x1'.split())
have_gd|={f'{a}' for a in os.listdir('/dev/null')} if False else set()
names=json.load(open('/home/claude/w/names.json'))[0]
fix={'iron':'Iron','chain':'Chain','lushCave':'Lush Cave','mushCave':'Mushroom Cave','mushCaveCave':'Giant Mushroom Cave','posterAtlas0':'','together':'Together','weMine':'We Mine','weNeedYou':'We Need You','sia':'','wood':'Wood','natural':'','surface':'','prop':'','forbidden':'Forbidden','smoothStone':'Smooth Stone','cornerIn':'Inner Corner','cornerOut':'Outer Corner','cornerPyramid':'Corner Pyramid','decoration':'','slope':'Slope','stone':'Stone Brick','wooden':'Wood','trappedWood':'Trapped Wood','ladder':'Ladder','wallpaper0':'Yellow Wallpaper','wallpaper1':'Pink Wallpaper','wallpaper2':'Blue Wallpaper'}
def nice(n,g):
    n=n.replace('slab2_half','halfSlabHalf').replace('slab43','threeQuarterSlab').replace('slab2','halfSlab').replace('slab4','quarterSlab').replace('stair2','stair').replace('stair4','steepStair').replace('decoration_researchFacility','lab').replace('prop_','')
    if g=='gd' and n in names and isinstance(names[n],str) and names[n].strip(): return names[n]
    size=[]; w=[]; num=None
    for p in n.split('_'):
        if re.fullmatch(r'[\d.]+x[\d.x]+',p): size.append(p)
        elif re.fullmatch(r'\d+',p): num=int(p)
        else:
            q=fix.get(p); 
            if q is None:
                m=re.fullmatch(r'(.*?)(\d+)',p); 
                if m and m[1]: p=m[1]; num=int(m[2])
                q=re.sub(r'(?<=[a-z])(?=[A-Z])',' ',p); q=q[:1].upper()+q[1:]
            if q: w.append(q)
    return ' '.join(size+w)+(f' {num+1}' if num else '')
PLANT=r'fern|flower|cattail|waterLily|lilypad|foliage|bush|kelp|coral|web|grass_|sprig|sapling|mistletoe|webs/|sticks|flowingWater|rift|quicksand|cloudBlock|footprint|wire|sprout'
def sound(p,g):
    q=p.lower()
    if re.search(r'plant|bush|fern|flower|foliage|mushroom|shroom|mushflat|lily|kelp|coral|grass|web|sprig|sapling|cactus|carpet|rug|plush|stuffed|pillow|banner|cloud|snowpile|tent|hedge',q): return 'vegetation'
    if re.search(r'glass|crystal|ice|window|bottle|beaker|snowglobe',q) and 'dice' not in q: return 'glass'
    if re.search(r'iron|metal|machine|pipe|rail|wire|chain|turret|cannon|console|screen|speaker|server|vent|light|trap|spike|fan|logic|pulse|sensor|teleport|pad|computer|robot|space|trophy|colony|atm|oven|stove|sink|fridge|shelfmetal',q): return 'metal'
    if re.search(r'brick|stone|rock|concrete|sand|statue|pillar|tomb|moon|arch|obelisk|checkboard|gnome|cauldron',q): return 'stone'
    if re.search(r'dirt|sand|mud',q): return 'dirt'
    return 'wood'
oldy={}
for l in open('yeeps.py').read().split("P='''")[1].split("'''")[0].split('\n'): a=l.split('|'); oldy[a[1].split('+')[0]]=(a[0],a[2],a[5])
oldy['1x1x2_redEyedGnome']=oldy.get('1x1x2_redEyedGnome'); renames=dict([('1x1_targetBlock','1x1_target'),('2x2_stuffedPresent','2x2x2_stuffedPresent'),('1x1_drum','1x1_drum'),('2x2_stuffedPumpkin','2x2x2_stuffedPumpkin'),('1x1_tokenCrate','1x1_worldTokenCrate'),('2x2x1_crtTV_base','2x2_screen'),('1x1_woodenDrum_snare','1x1_drumSnare'),('1x2_shoeRack','shoeRack'),('2x2_questionMark','prop_comicQuestion'),('2x1_exclamationMark','prop_comicExclamation'),('1x1x1_trophy_100k','1x1_stuffedTrophie_youtube100k'),('1x1_scaffold','1x1_scaffolding'),('2x1_plushRecordPlayer','1x1x2_recordPlayer'),('2x2_cog','prop_cog'),('2x2x2_oxygenTanks','prop_2x2x2_oxygenTanks'),('1x1_vent','2x2_ventOneWay')])
want={renames.get(k,k):v for k,v in oldy.items() if v}
want['2x2_screen']=('crt_tv','Camera Screen',want['2x2_screen'][2])
YP=pickle.load(open('/home/claude/w/yeeps.pkl','rb')); EX=pickle.load(open('/mnt/user-data/uploads/Go Deep/Minecraft mod/work/extra.pkl','rb')); P_,M_,X_=G['y']
X_['vc']=dict(name='vc',shader='Organic',tex={},col={},fl={'_UseVertexColors':'1'})
for k,sc in {'2x2_cake_Full':2.1,'2x2x2_spaceCrate':1,'1x1_sink':1,'1x1_healthPack_big':1.2,'1x1_ammoCrate':1,'1x1_beaker':1,'1x1_testTubes':1,'1x1_dumbBell':1,'1x1_sprayCan':1}.items():   # meshes no prefab uses
    m=dict(EX.get('ingredients_cake' if 'cake' in k else k) or YP[k]); m['subs']=[np.array(z).reshape(-1,3) for z in m['subs']]; M_['ex'+k]=m; P_['Resources/mapobjects/loose/'+k]=[dict(path=k,on=True,M=np.diag([sc,sc,sc,1.]),R=np.eye(4),mesh='ex'+k,mats=['vc'])]
# plot stakes, sign and rope, and the islands from the sky: scene objects, not blocks, in the game
import pickle as _p
_W='/mnt/user-data/uploads/Go Deep/Minecraft mod/work/'; _k=_p.load(open(_W+'mark.pkl','rb')); _k.update(_p.load(open(_W+'bg.pkl','rb'))[1]); GP,GM,GX=G['gd']; GX['opaque']=next(x for x in GX.values() if x['name']=='Opaque_Atlas.mat')
plain=next(i for i in range(len(OP)) if OP[i][...,:3].std()<1)
def rope():
    n=16; v=[]; t=[]
    for i in range(n+1):
        q=i/n; y=max(.016,.16-q*(1-q)); v+=[[(q-.5)*.5,y+.0156*b,.0156*c] for b,c in ((1,1),(1,-1),(-1,-1),(-1,1))]
    for i in range(n):
        for j in range(4): a,b,c,d=i*4+j,i*4+(j+1)%4,i*4+4+(j+1)%4,i*4+4+j; t+=[[a,c,b],[a,d,c]]
    c=(np.array([.992,.973,.949])+.055)/1.055; return dict(v=np.array(v),col=np.tile(np.r_[c**2.4,plain/255],(len(v),1)),uv=None,subs=[np.array(t)])
LOOSE={'plotMarker_post':('Plot Marker',_k['22392967d95e6824cb3457c9b433b80e'],1),'plotMarker_sign':('Plot Sign',_k['aab14ba034896b646983eb372a2a5bf7'],1),'plotMarker_rope':('Plot Rope',rope(),1)}
for i,g_ in enumerate(('e0269e3811b1cf64da2979c2547e8da0','440717f9bcd2b3b4f9be07c7f91f1d87','f382994d10b2b464dbf698a3ded39df2')):
    m=dict(_k[g_]); m['col']=m['col'].copy(); q_=m['col'][:,:3]; m['col'][:,:3]=np.where(q_<=.04045,q_/12.92,((q_+.055)/1.055)**2.4); m['col'][:,3]=plain/255; LOOSE[f'floatingIsland_rock_{i}']=(f'Floating Island {i+1}',m,.49/np.ptp(m['v'],axis=0).max())
PLACE={}
for k,(t,m,sc) in LOOSE.items():
    GM['ex'+k]=m; GP['Blocks/loose/'+k]=[dict(path=k,on=True,M=np.diag([sc,sc,sc,1.]),R=np.eye(4),mesh='ex'+k,mats=['opaque'])]; names[k]=t
    lo_,hi_=m['v'].min(0)*sc*2,m['v'].max(0)*sc*2; PLACE[k]=(sc,[.5-(lo_[0]+hi_[0])/2,-lo_[1],.5+(lo_[2]+hi_[2])/2])
_p.dump(PLACE,open('place.pkl','wb'))
SKIP=r'generatedmapobjectprefabs|ingredientspawners|barrier/|emptyvoid|legacy/|npcSpawner|mobSpawner|Spawner_|_powered$|_staff$|_vip$|teamOnly|forbidden_text|gyatt|asteroidSpawner|wireless|hiddenWire|Passageway|temp lol|deadly'
LONG=[]; rows=[]; seen={}; skipped=collections.Counter(); prev=[]; big=[]; TAG={}
def quads(faces,info):
    """polygons -> quads of 4 x (x y z u v), positions 1/1024 block, uv 1/65535"""
    r=[]
    for k,p,u in faces:
        q=place(k,u,info)
        for i in range(1,len(p)-1,2):
            ix=[0,i,i+1,min(i+2,len(p)-1)]; r.append(np.c_[(p[ix]*1024).round().clip(-32768,32767),(q[ix].clip(0,1)*65535).round()])
    return np.array(r).reshape(-1,4,5)
def store(name,lists,parts):
    INDEX.append((name,parts,[len(l) for l in lists])); BIN.append(b''.join(np.concatenate([l[...,:3].astype('>i2').astype('>u2'),l[...,3:].astype('>u2')],2).astype('>u2').tobytes() for l in lists))
rnd=lambda a:[round(float(z),4) for z in a]
FY=[('south',0),('west',90),('north',180),('east',270)]
JOIN=[]
def tidy(raw,n,lo,c):
    out=[]
    for k,p,u in raw:
        q=p.copy(); q[:,0]+=n[0]/2-c[0]; q[:,1]-=lo[1]; q[:,2]+=1-n[2]/2-c[2]; out.append((k,q,u))
    return out
def finish(raw,cells=True):
    out=[]
    for k,p,u in raw:
        P=[np.c_[p,u]]
        if k[0]=='t': P=cut(cut(P,3,0),4,0)
        nv=np.cross(p[1]-p[0],p[2]-p[0]); nl=np.linalg.norm(nv); big_=nl>.12 and np.abs(nv).max()>.99*nl      # flat faces of any size stop at block edges, for even shading
        if cells:
            for ax in range(3):
                if np.ptp(p[:,ax])>1.02 or big_: P=cut(P,ax,0)
        for q in P:
            n=np.cross(q[1,:3]-q[0,:3],q[2,:3]-q[0,:3])
            if len(q)>3 or (n@n)>1e-10: out.append((k,q[:,:3],q[:,3:]))
    return out
def cellof(faces,n):
    if not faces: return np.zeros((0,3),int)
    m=np.array([f[1].mean(0)-1e-3*np.cross(f[1][1]-f[1][0],f[1][2]-f[1][0])/max(1e-9,np.linalg.norm(np.cross(f[1][1]-f[1][0],f[1][2]-f[1][0]))) for f in faces])
    return np.stack([np.clip(np.floor(m[:,0]),0,n[0]-1),np.clip(np.floor(m[:,1]),0,n[1]-1),np.clip(np.floor(m[:,2]),1-n[2],0)],1).astype(int)
def samples(fs):
    """points spread over the faces, about 1/12 block apart"""
    out=[]
    for _,p,_ in fs:
        for i in range(1,len(p)-1):
            a,b,c=p[0],p[i],p[i+1]; n=int(min(14,max(1,np.ceil(max(np.linalg.norm(b-a),np.linalg.norm(c-a),np.linalg.norm(c-b))*12)))); u,v=np.meshgrid(np.arange(n+1)/n,np.arange(n+1)/n); k=u+v<=1.0001; u,v=u[k],v[k]; out.append(a+u[:,None]*(b-a)+v[:,None]*(c-a))
    return np.concatenate(out) if out else np.zeros((0,3))
def hit(P):
    """collision boxes (sixteenths) hugging the points inside one block: up to 8, joined where that adds little empty space"""
    if not len(P): return ''
    P=P.clip(0,1); o=(P>=.5)@np.array([1,2,4]); B=[]
    for k in range(8):
        q=P[o==k]
        if len(q):
            a=np.floor(q.min(0)*16+.01).astype(int); b=np.ceil(q.max(0)*16-.01).astype(int)
            for j in range(3):
                if b[j]-a[j]<2: a[j]=max(0,min(14,a[j]-(0 if a[j]==0 else 1))); b[j]=a[j]+2
            B.append((a,b))
    vol=lambda q:int(np.prod(q[1]-q[0])); go=True
    while go and len(B)>1:
        go=False; best=None
        for i in range(len(B)):
            for j in range(i):
                u=(np.minimum(B[i][0],B[j][0]),np.maximum(B[i][1],B[j][1])); w=vol(u)-vol(B[i])-vol(B[j])
                if best is None or w<best[0]: best=(w,i,j,u)
        if best[0]<=max(160,.22*vol(best[3])) or len(B)>6: B=[x for k,x in enumerate(B) if k not in best[1:3]]+[best[3]]; go=True
    return ' '.join(','.join(map(str,[*a,*b])) for a,b in B)
def swing(o,T,m,deg):
    a=math.radians(deg); R=np.eye(4); R[0,0]=R[2,2]=math.cos(a); R[0,2]=math.sin(a); R[2,0]=-math.sin(a); return T@R
def door(path,ps,g):
    if 'Crate' in path and any('/lid' in o['path'] or 'keyLatch' in o['path'] for o in ps):       # loot crates: the lid swings up, the padlock goes
        L=[o for o in ps if re.search('/lid$',o['path'])]
        def f(o,T,m):
            if 'keyLatch' in o['path']: return T@np.diag([0,0,0,1.])
            if not L or '/lid' not in o['path']: return T
            p=(np.linalg.inv(ROOT[g](ps))@L[0]['M'])[:3,3]; a=math.radians(105); S=np.eye(4); S[1:3,1:3]=[[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]]; S[:3,3]=p-S[:3,:3]@p; return S@T
        return f
    leaf=[o for o in ps if re.search(r'_door[LR]?$|[Hh]inge\w*/|Hinge/',o['path'])]
    if not leaf or not re.search('door|wardrobe',path,re.I): return None
    ids={id(o) for o in leaf}
    def f(o,T,m):
        if id(o) not in ids: return T
        c=(m['v'].min(0)+m['v'].max(0))/2; ext=np.ptp(m['v'],axis=0)
        if g=='gd' or 'Hinge' in o['path']: return swing(o,T,m,88 if c[0]>0 else -88)
        # slides away towards its hinge side
        d=T[:3,3].copy(); ax=int(np.abs(d).argmax()); S=np.eye(4); lim=(T[:3,:3]@np.array([m['v'].min(0),m['v'].max(0)]).T).T+d; e=lim[np.abs(lim[:,ax]).argmax(),ax]
        S[ax,ax]=.1; S[ax,3]=e*.9; return S@T
    return f
FORCE=set(); LAYOUT=json.load(open('layout.json')) if os.path.exists('layout.json') else {}
def add(name,title,path,ps,g,tab,snd,craft=None):
    global LO
    LO=0; raw=prefab(g,ps)
    if not raw: skipped['nothing to draw']+=1; return
    v=np.concatenate([p for _,p,_ in raw]); lo,hi=v.min(0),v.max(0); LO=np.array([lo[0],lo[1],lo[2]])
    if any(k[0]=='t' for k,_,_ in raw): raw=prefab(g,ps)
    dr=door(path,ps,g); rawo=prefab(g,ps,dr) if dr else None
    size=hi-lo
    if dr and size[1]<=1.6 and size[2]>1.5:      # doors modelled lying down: stand them up
        st=lambda r:[(k,np.stack([p[:,0],-p[:,2],p[:,1]],1),u) for k,p,u in r]; raw,rawo=st(raw),st(rawo); v=np.concatenate([p for _,p,_ in raw]); lo,hi=v.min(0),v.max(0); size=hi-lo
    tree=re.search(r'natural_tree|natural_sapling|_tree_|mushflat',path) is not None
    n=[max(1,int(math.floor(s+.55))) for s in size]
    if tree or re.search(r'/post|_post_|chain|lattice|flower|foliage|sprig',path) and max(n[0],n[2])<=2 and 'iron_post' not in path: n[0]=n[2]=1
    c=(lo+hi)/2
    if tree: c=np.array([0,c[1],0])
    if g=='gd' and re.search(r'iron_post_(corner|end|nib)|stone_wall_(corner|end)|_0_5x1x0_5$|corner_joint',name) and (lo[[0,2]]>=-np.array(n)[[0,2]]/2-.03).all() and (hi[[0,2]]<=np.array(n)[[0,2]]/2+.03).all(): c=np.array([0,c[1],0]); JOIN.append(name)      # pieces the game keeps off-centre so they meet their neighbours
    huge=re.search('colony_drill|colony_radioTower|mushroom_10x10',path) is not None
    if max(n)>16 and not huge: big.append(name); return
    plant=re.search(PLANT,path) is not None and not re.search(r'wired|wirePile|wireSpool|mushflat|Antenn',path)
    if tree or '_sprig_' in path:            # roots go into the ground, as deep as the game's stumps do
        sink=.9 if 'oak' in path or 'pine_1x1x10' in path else 1.2 if 'mushroom' in path else 1.54
        if 'sprig' in path: sink=.9
        if 'sapling' in path or 'mushflat' in path: sink=0
        lo=lo+np.array([0,sink,0])
    if '/iron_post/' in path and n[1]==1 and size[1]<.9: lo=lo-np.array([0,(1-size[1])/2,0])      # posts run through the middle of the block, like in the game
    faces=finish(tidy(raw,n,lo,c)); key=hashlib.md5(b''.join(np.round(np.sort(np.round(p,2).reshape(-1)),2).tobytes()+str(k).encode() for k,p,_ in sorted(faces,key=lambda f:(str(f[0]),tuple(np.round(f[1].mean(0),2)))))).hexdigest()
    if key in seen and not craft and name not in FORCE: skipped['looks the same as another']+=1; return
    seen[key]=name; cell=cellof(faces,n); occ={tuple(x) for x in cell}
    if tree: real=collections.Counter(map(tuple,np.floor(samples(faces)-1e-4).astype(int).tolist())); occ={(0,y,0) for y in range(min(n[1],8))}; cell=np.stack([np.zeros(len(cell),int),np.clip(cell[:,1],0,min(n[1],8)-1),np.zeros(len(cell),int)],1)
    if huge and not tree:                    # one of a kind and enormous: solid along its main parts only
        cn=collections.Counter(map(tuple,cell.tolist())); keep=[q for q,_ in cn.most_common(128)]; low=[q for q in cn if q[1]<=2]; keep=(sorted(set(low),key=lambda q:-cn[q])+[q for q in keep if q not in low])[:128]
        occ=set(keep); K_=np.array(keep); cell=np.array([K_[np.abs(K_-c_).sum(1).argmin()] for c_ in cell])
    CAP=128
    if len(occ)>128 and name in FORCE:            # the big terrain pieces: every cell inside is part of it
        shell=set(occ); occ|={(x,y,-z) for x in range(n[0]) for y in range(n[1]) for z in range(n[2])}; CAP=len(occ); INNER={q for q in occ if all(tuple(np.add(q,e)) in occ for e in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)))}
    else: INNER=set()
    if len(occ)>CAP: big.append(name); return
    parts=sorted(occ|{(0,0,0)},key=lambda q:(q!=(0,0,0),q[1],-q[2],q[0]))
    if tree:            # the picture hangs on the trunk; leaves and caps get their own solid cells so you can stand on them
        parts+=[q for q,k in real.most_common(400) if q not in occ and k>=12 and max(map(abs,q))<16 and q[1]>=0][:128-len(parts)]
    # Sodium only draws 8 blocks past a chunk section: every face must sit near the cell that draws it
    if faces and (np.ptp(allv:=np.concatenate([p for _,p,_ in faces]),axis=0).max()>8):
        fl=np.array([p.min(0) for _,p,_ in faces]); fh=np.array([p.max(0) for _,p,_ in faces]); mid=(fl+fh)/2
        for _ in range(400):
            ar=np.array(parts); ok=((fl[:,None]-ar[None]>=-7.9)&(fh[:,None]-ar[None]<=8.9)).all(2); no=~ok.any(1)
            if not no.any(): break
            c_=np.floor(mid[no]); u_,ct=np.unique(c_,axis=0,return_counts=True)
            if len(parts)>=CAP:                      # make room: drop a cell others can cover for
                sup=ok.sum(1); free=[i for i in range(len(parts)-1,0,-1) if not (ok[:,i]&(sup==1)).any()]
                if not free: break
                parts.pop(free[0])
            parts.append(tuple(int(x) for x in u_[ct.argmax()]))
        ar=np.array(parts); ok=((fl[:,None]-ar[None]>=-7.9)&(fh[:,None]-ar[None]<=8.9)).all(2); dist=np.abs(ar[None]-cell[:,None]).sum(2)+np.where(ok,0,1e6); near=dist.argmin(1); cur_ok=np.array([ok[i][(ar==cell[i]).all(1)].any() for i in range(len(faces))]); cell=np.where(cur_ok[:,None],cell,ar[near]); LONG.append((name,int((~ok.any(1)).sum()),len(parts)))
    if name in LAYOUT:       # released blocks keep their part numbers, or the ones already standing in worlds would scramble
        parts=[tuple(map(int,c_.split(':')[0].split(','))) for c_ in LAYOUT[name][0].split('@')[0].split(';')]; ar=np.array(parts)
        if faces:
            fl=np.array([p.min(0) for _,p,_ in faces]); fh=np.array([p.max(0) for _,p,_ in faces]); ok=((fl[:,None]-ar[None]>=-7.9)&(fh[:,None]-ar[None]<=8.9)).all(2); cell=ar[(np.abs(ar[None]-cell[:,None]).sum(2)+np.where(ok,0,1e6)).argmin(1)]
            if not ok.any(1).all(): print('TOO FAR',name,int((~ok.any(1)).sum()))
    keys={k for k,_,_ in raw}; tx,info=sheet(keys)
    if info and len(info[1])>64: big.append(name+'?'); return
    textures={'palette':'yeepmod:block/'+tx,'particle':'yeepmod:block/'+tx}
    NP=len(parts); lists=[]; opens=[]; solid=re.search(r'slope|stair|[rR]ock|/sand|dirt|pyramid|stump|slab|_wooden|sandstone|snowPile',path) is not None and not dr and not plant
    allp=np.concatenate([p[[0,i,i+1]] for _,p,_ in faces for i in range(1,len(p)-1)]).reshape(-1,3,3); spec=[]; oboxes=[]; 
    if dr: fo=finish(tidy(rawo,n,lo,c)); co=cellof(fo,n); oc={tuple(x):0 for x in parts}; arr=np.array(parts); co=np.array([arr[np.abs(arr-x).sum(1).argmin()] for x in co])
    SP=samples(faces); SC=np.floor(SP-1e-4).astype(int)
    if not tree: SC=np.stack([SC[:,0].clip(0,n[0]-1),SC[:,1].clip(0,n[1]-1),SC[:,2].clip(1-n[2],0)],1)
    for i,q in enumerate(parts):
        sel=(cell==q).all(1); fs=[f for f,s in zip(faces,sel) if s]
        lists.append(quads(fs,info)); D({'fabric:type':'yeepmod:part','mesh':name,'part':i,'textures':textures},f'models/block/{name}_{i}.json')
        if solid and not tree: bx=columns(allp,q)
        else: bx=hit(SP[(SC==q).all(1)]-np.array(q)) if len(SP) else ''
        if tuple(q) in INNER: bx='0,0,0,16,16,16'
        spec.append(','.join(map(str,q))+':'+bx)
        if dr:
            fs=[f for f,s in zip(fo,(co==q).all(1)) if s]; opens.append(quads(fs,info)); D({'fabric:type':'yeepmod:part','mesh':name,'part':i,'mode':'open','textures':textures},f'models/block/{name}_open_{i}.json')
            # open: only what is still inside this cell blocks you
            w=[f[1]-np.array(q) for f in fs]; w=[x for x in w if x.min()>-.05 and x.max()<1.05]; b=hit(np.concatenate([samples([(0,x,0)]) for x in w])) if w else ''
            if b:
                b=' '.join(c_ for c_ in b.split() if not (lambda z:z[3]-z[0]>=13 and z[4]-z[1]>=13)(list(map(int,c_.split(',')))))
            oboxes.append(b)
    store(name,lists+opens,parts); flatd=np.ptp(allp.reshape(-1,3),axis=0); ctr=(allp.reshape(-1,3).max(0)+allp.reshape(-1,3).min(0))/2
    D({'fabric:type':'yeepmod:part','mesh':name,'part':-1,'textures':textures,'display':disp(flatd,ctr)},f'models/block/{name}_item.json'); D({'model':{'type':'minecraft:model','model':f'yeepmod:block/{name}_item'}},f'items/{name}.json')
    # upright version for flat building pieces
    up=None
    if not dr and n[1]==1 and len(parts)>1 and re.search(r'/(brick|concrete|iron|smoothStone|stone|wood|glass|carpet|checkboardfloor|hardwoodfloor|rivetedmetal|wallpaper\d|wooden|woodenstashes|rugs|reinforced|ironDecorations|woodDecorations|stoneDecorations|log|iron_post|iron_chain|stone_wall|stuffed|grate|decoration)/',path) and 'slope' not in path and all(q[1]==0 for q in parts):
        kind='beam' if n[2]==1 else 'plate'; cf=(lambda q:(-q[1],q[0],q[2])) if kind=='beam' else (lambda q:(q[0],-q[2],q[1])); pf=(lambda p:np.stack([1-p[:,1],p[:,0],p[:,2]],1)) if kind=='beam' else (lambda p:np.stack([p[:,0],1-p[:,2],p[:,1]],1)); us=[]
        for i,q in enumerate(parts):
            uq=np.array(cf(q)); D({'fabric:type':'yeepmod:part','mesh':name,'part':i,'mode':kind,'textures':textures},f'models/block/{name}_up_{i}.json'); nb=[]
            for b in spec[i].split(':')[1].split():
                z=np.sort((pf(np.array(list(map(float,b.split(',')))).reshape(2,3)/16+np.array(q))-uq)*16,0).round().astype(int); nb.append(','.join(map(str,z.reshape(-1))))
            us.append(','.join(map(str,uq))+':'+' '.join(nb))
        up=(';'.join(us),kind)
    N=max(2,len(parts)); vs={}
    for f,y in FY:
        for i in range(N):
            for e in (('',''),('_up',',upright=true')) if up else (('',''),('_open',',open=true')) if dr else (('',''),):
                m={'model':f'yeepmod:block/{name}{e[0]}_{i if i<len(parts) else 0}'}
                if y: m['y']=y
                vs[f'facing={f},part={i}'+(e[1] or (',upright=false' if up else ',open=false' if dr else ''))]=m
    D({'variants':vs},f'blockstates/{name}.json')
    json.dump({"type":"minecraft:block","pools":[{"rolls":1.0,"condition":{"type":"minecraft:match_block","blocks":f"yeepmod:{name}","state":{"part":"0"}},"entries":[{"type":"minecraft:item","name":f"yeepmod:{name}"}]}]},open(OUT+f'/data/yeepmod/loot_table/blocks/{name}.json','w'))
    li=14 if re.search(r'[lL]ight(?!House|ning|weight)|lantern|torch|candle|lamp|campfire|glow|fireplace|neon|lava|chandelier|jackO',path) and not re.search('lightEmitting/colony_spot.*x',path) and 'flashlight' not in path else 0
    kind='sized'+(',door' if dr else '')+(',plant' if plant else '')
    rows.append([name,snd,{'wood':1.5,'stone':2,'metal':2.5,'vegetation':.4,'glass':.4,'dirt':.7}[snd],li,kind,len(parts),';'.join(spec)+('@'+up[0]+'@'+up[1] if up else ''),tab,'/'.join(oboxes) if dr else ''])
    TAG[name]=(title,path,craft); prev.append((name,faces,info,tx,n))
snake=lambda s: re.sub(r'_+','_',re.sub(r'(?<=[a-z0-9])(?=[A-Z])','_',s).replace('.','_').replace('-','_').lower()).strip('_')
only=sys.argv[1] if len(sys.argv)>1 else None
P=G['gd'][0]
order=['wood','stone','smoothStone','brick','concrete','iron','log','doors','glass','woodDecorations','stoneDecorations','ironDecorations','iron_post','iron_chain','stone_wall']
gk=sorted(P,key=lambda k:(order.index(k.split('/')[1]) if k.split('/')[1] in order else 50,k))
for a,z,t in (('supply','supply','Supply'),('tool','tool','Tool'),('weapon','weapon','Weapon')):      # these keep their old names
    for i,b in enumerate(('','Large ')): add(f"{'large_' if i else ''}{a}_crate",f'{b}{t} Crate',f'/lootCrates/lootCrate_{z}_tier{i}',P[f'Blocks/lootCrates/lootCrate_{z}_tier{i}'],'gd','G','metal',' ')
for k in gk:
    n=k.split('/')[-1]
    if n in have_gd or re.match(r'wood_(pal|plank)',n) or (only and not re.search(only,k)): continue
    add('gd_'+snake(n),nice(n,'gd'),k.replace('Blocks',''),P[k],'gd','G',sound(k,'gd'))
for r in rows:                             # an emptied crate leaves nothing behind
    if r[0] in ('supply_crate','large_supply_crate','tool_crate','large_tool_crate','weapon_crate','large_weapon_crate','gd_loot_crate_locked_bear','gd_new_player_supply_crate'):
        assert 'door' in r[4],r; r[1]='wood' if 'supply' in r[0] or 'bear' in r[0] else 'metal'; r[8]='/'.join(c_.split(':')[1] for c_ in r[6].split(';')); f_=OUT+f'/data/yeepmod/loot_table/blocks/{r[0]}.json'; j_=json.load(open(f_)); j_['pools'][0]['condition']['state']['open']='false'; json.dump(j_,open(f_,'w'))
P=G['y'][0]
yo=['wooden','brick','carpet','checkboardfloor','hardwoodfloor','rivetedmetal','wallpaper0','wallpaper1','wallpaper2','glass','complexglass']
for k in sorted(P,key=lambda k:(k.split('/')[-1] not in want,yo.index(k.split('/')[2]) if k.split('/')[2] in yo else 50,k)):
    n=k.split('/')[-1]; p=k[20:]
    if only and not re.search(only,k): continue
    if n in want: w=want.pop(n); add(w[0],w[1],p,P[k],'y','Y',sound(p,'y'),w[2]); continue
    if re.search(SKIP,k): skipped['spawners, invisible and powered copies']+=1; continue
    if re.fullmatch(r'(1x1|1x2|1x4|1x8|2x2|2x4|2x2x2|1x1_slab[24]\w*|1x1_slab43|1x1_slope|1x1_slope_corner\w+|1x[24]x[12]_slope|1x1_stair2\w*|1x4_stair2)_wooden',n) and not re.search('Pyramid|half',n): skipped['already there in every colour']+=1; continue
    add('y_'+snake(n),nice(n,'y'),p,P[k],'y','Y',sound(p,'y'))
# blocks asked for by name, from Yeeps 2.36
_U='/mnt/user-data/uploads/Go Deep/Minecraft mod/work/'; P6,M6,X6=pickle.load(open(_U+'yeeps36.pkl','rb')); DEC=pickle.load(open(_U+'yeeps_dec.pkl','rb')); _,MI,XI=(lambda z:(z[0],z[1],z[2]))(pickle.load(open(_U+'items_y.pkl','rb'))); PI=pickle.load(open(_U+'items_y.pkl','rb'))[0]['Item_SuperpowerModule']; MY,XY=G['y'][1],G['y'][2]
for f_ in os.listdir('/home/claude/x36/Resources/mapobjects'):
    for q_ in os.listdir('/home/claude/x36/Resources/mapobjects/'+f_): shutil.copy(f'/home/claude/x36/Resources/mapobjects/{f_}/{q_}',XD+'n36_'+q_)
for k,m in M6.items(): MY['n'+k]=m
for k,x in X6.items(): XY['n'+k]=dict(x,tex={a:('n36_'+b[0].split('/')[-1],b[1]) for a,b in x['tex'].items() if b[0]})
for k in ('cardboard','lips'): XY['n'+k]=dict(name=k,shader='Organic',tex={},fl={},col={'_Color':{'cardboard':'{r: .72, g: .54, b: .36}','lips':'{r: .86, g: .13, b: .22}'}[k]})
def disc(a):      # a flat piece of cardboard, as deep as the game's
    a=np.array(a); n_=len(a); v=np.r_[np.c_[a,np.full(n_,-.012)],np.c_[a,np.full(n_,.012)]]; t=[]
    for i in range(1,n_-1): t+=[[0,i+1,i],[n_,n_+i,n_+i+1]]
    for i in range(n_): j=(i+1)%n_; t+=[[i,j,n_+j],[i,n_+j,n_+i]]
    return dict(v=v,col=None,uv=None,subs=[np.array(t)[:,::-1]])
SH={'CardboardCircle':disc([(.09*math.cos(q*math.pi/10),.09*math.sin(q*math.pi/10)) for q in range(20)]),'CardboardSquare':disc([(-.085,-.085),(.085,-.085),(.085,.085),(-.085,.085)]),'CardboardEquilateralTriangle':disc([(-.1,-.075),(.1,-.075),(0,.098)])}
ICON={'Dash':(5,4),'DoubleJump':(5,5),'HoldLaser':(4,3)}; _ic=cv2.imread(_U+'powerModules_icons.png')
glob36=[m for o in P6[next(k for k in P6 if k.endswith('ingredientSpawner_egg'))] for m in o['mats'] if X6[m]['name']=='GlobalColorPalette_0.mat'][0]
SAME={'1x1_drumSnare','2x2x2_cauldron','prop_2x2x2_spaceCrate'}      # the mod already has these three
TITLE={'lootCrate_military':'Military Loot Crate','lootCrateLoadingConsole':'Loot Crate Loading Console','flagSpawner':'Flag Spawner','woodenTradingTable':'Wooden Trading Table','cardPurchaseConsole':'Card Purchase Console','cardChallengeBoard':'Card Challenge Board','resetSupplyDropBlock':'Reset Supply Drop','prop_paintBucket':'Paint Bucket','prop_sprayCans':'Spray Cans','prop_wetPaint':'Wet Paint Sign'}
for k in P6:
    n=k.split('/')[-1]; ps=[dict(o,mesh='n'+o['mesh'],mats=['n'+m for m in o['mats']]) for o in P6[k]]
    if n in SAME: continue
    if 'itemDecorationSpawner' in n:
        w=n.split('_')[-1]; ps=[o for o in ps if 'decorationLOD0' not in o['path']]; T=np.eye(4)
        if w in SH: m_,mt,h_=SH[w],['ncardboard'],-.15+{'CardboardCircle':.09,'CardboardSquare':.085,'CardboardEquilateralTriangle':.075}[w]
        elif w=='TopHat': m_,mt=DEC['topHat'],['n'+glob36]*2; T[:3,:3]=[[1.3,0,0],[0,0,1.3],[0,-1.3,0]]; h_=-.15+.0275*1.3
        elif w=='BadgeLips': m_,mt=DEC['badgeLips.002'],['nlips']; T[:3,:3]*=2; h_=-.15+.066
        else: m_,mt=DEC['gadgetAccessory_googlyEye_LOD1'],['n'+glob36]*2; T[:3,:3]=np.diag([-2,2,-2]); h_=-.15+.081
        T[1,3]=h_; MY['dec'+w]=m_; ps.append(dict(path=n+'/item',on=True,M=T,mesh='dec'+w,mats=mt))
    if 'superpowerSpawner' in n:
        w=n.split('_')[-1]; y_,x_=ICON[w]; cv2.imwrite(XD+f'n36_power_{w}.png',_ic[y_*128:y_*128+128,x_*128:x_*128+128]); XY['npow'+w]=dict(name='power',shader='Organic',tex={'_MainTex':(f'n36_power_{w}.png','m_Scale: {x: 1, y: 1}')},col={'_Color':'{r: 1, g: 1, b: 1}'},fl={'_SampleTexture':'1'}); T=np.eye(4); T[1,3]=-.2+.147+.01
        for o in PI: MY['pm'+o['mesh']]=MI[o['mesh']]; ps.append(dict(path=n+'/module',on=True,M=T,mesh='pm'+o['mesh'],mats=['npow'+w] if 'Label' in o['path'] else ['n'+glob36]))
    for o in ps: o['R']=np.eye(4); o['R'][:3,3]=0
    root=[o for o in ps if '/' not in o['path']]
    if root:
        for o in ps: o['R'][:3,3]=root[0]['M'][:3,3]
    nm='y_'+snake(n); FORCE.add(nm); add(nm,TITLE.get(n) or nice(n,'y').replace('Npc','NPC'),k[20:],ps,'y','Y',sound(k[20:],'y'))
got={r[0] for r in rows}; print('ASKED',len(FORCE),'missing',FORCE-got,[(r[0],r[5]) for r in rows if r[0] in FORCE and r[5]>60])
# the map's background islands, blocky: hidden from the menus, drawn far bigger by display objects
from isl import island
ISO={}; VOX=6
for i,(_,M,q) in enumerate(_p.load(open(_W+'bg.pkl','rb'))[0]):
    o,Q,shp=island(M,_k[q],VOX,100,(1,2,4)); name=f'gd_sky_island_{i}'; g=max(shp); ISO[name]=(o,VOX*g)
    fs=[(('c',((53,85,63),(85,67,53),(91,71,39),(60,67,79))[c-1]),p/g,np.zeros((4,2))) for c,p in Q]
    for k,_,_ in fs: sheet({k})
    store(name,[quads(fs,None)],[(0,0,0)]); T_={'palette':'yeepmod:block/all_flat','particle':'yeepmod:block/all_flat'}
    D({'fabric:type':'yeepmod:part','mesh':name,'part':0,'textures':T_},f'models/block/{name}_0.json'); D({'fabric:type':'yeepmod:part','mesh':name,'part':-1,'textures':T_,'display':disp(np.ones(3),np.array([.5,.5,.5]))},f'models/block/{name}_item.json'); D({'model':{'type':'minecraft:model','model':f'yeepmod:block/{name}_item'}},f'items/{name}.json')
    D({'variants':{f'facing={f},part={k}':{'model':f'yeepmod:block/{name}_0',**({'y':y} if y else {})} for f,y in FY for k in (0,1)}},f'blockstates/{name}.json')
    rows.append([name,'stone',2,0,'sized',1,'0,0,0:0,0,0,16,16,16','N','']); TAG[name]=(f'Sky Island {i+1}','/loose/sky_island',None)
_p.dump(ISO,open('iso.pkl','wb'))
write_sheets()
seen_g={TAG[r[0]][0] for r in rows if r[7]=='G'}
for r in rows:
    if r[7]=='Y' and TAG[r[0]][0] in seen_g: TAG[r[0]]=('Yeeps '+TAG[r[0]][0],)+tuple(TAG[r[0]][1:])
c=collections.Counter(TAG[r[0]][0] for r in rows)          # same title twice: number them
i=collections.Counter()
for r in rows:
    t,*o=TAG[r[0]]
    if c[t]>1: i[t]+=1; TAG[r[0]]=(f'{t} {i[t]}' if i[t]>1 else t,*o)
for r in rows: assert len(r)==9
with open(OUT+'/godeep_meshes.bin','wb') as f:
    f.write(struct.pack('>i',len(INDEX)))
    for (n,parts,cn),b in zip(INDEX,BIN):
        e=n.encode(); f.write(struct.pack('>H',len(e))+e+struct.pack('>HH',len(parts),len(cn))); f.write(b''.join(struct.pack('>bbb',*map(int,q)) for q in parts)); f.write(struct.pack('>%di'%len(cn),*cn)+b)
print('quads',sum(sum(c) for _,_,c in INDEX),'bin MB',os.path.getsize(OUT+'/godeep_meshes.bin')/1e6)
for r in rows:
    if r[0] in LAYOUT: r[6],r[8]=LAYOUT[r[0]]
json.dump([rows,TAG],open('reg3.json','w')); pickle.dump(prev,open('prev3.pkl','wb'))
st=sum(max(2,r[5])*4*(2 if '@' in r[6] or 'door' in r[4] else 1) for r in rows)
print('reach fixed',LONG); print('blocks',len(rows),'gd',sum(r[7]=='G' for r in rows),'yeeps',sum(r[7]=='Y' for r in rows),'states',st,'doors',[r[0] for r in rows if 'door' in r[4]],'flat colours',len(flat),'sheets',len(sheets)); print(dict(skipped),'too big',len(big),big); print('old props not matched',want)
print(os.popen(f'du -sm {OUT}; find {OUT} -type f | wc -l').read())
