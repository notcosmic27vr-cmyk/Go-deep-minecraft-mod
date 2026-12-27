import pickle,re,json,struct,math,numpy as np,cv2,moderngl
W,pal=pickle.load(open('w.pkl','rb')); J='/home/claude/b/jar/'; A=J+'assets/yeepmod/'; R=126
raw=open('/home/claude/b/res3/godeep_meshes.bin','rb').read(); M={}; p=4
for _ in range(struct.unpack('>i',raw[:4])[0]):
    l=struct.unpack('>H',raw[p:p+2])[0]; n=raw[p+2:p+2+l].decode(); p+=2+l; c,q=struct.unpack('>HH',raw[p:p+4]); p+=4; cells=np.frombuffer(raw[p:p+3*c],'i1').reshape(-1,3); p+=3*c; cn=struct.unpack('>%di'%q,raw[p:p+4*q]); p+=4*q; ls=[]
    for k in cn: b=np.frombuffer(raw[p:p+k*40],'>i2').reshape(-1,4,5); ls.append((b[...,:3].astype('f4')/1024,(b[...,3:].astype('i4')&65535).astype('f4')/65535)); p+=k*40
    M[n]=(cells,ls)
IM={}
def tex(t):
    if t not in IM: i=cv2.imread(A+'textures/'+t.split(':')[1]+'.png',-1); IM[t]=i[...,[2,1,0]]
    return IM[t]
BS={}; MD={}
def model(s):
    if not s.startswith('yeepmod:'): return None
    n,_,pr=s[8:].partition('['); 
    if n not in BS: BS[n]=json.load(open(A+f'blockstates/{n}.json')).get('variants',{})
    want=set(pr[:-1].split(',')); v=next((v for k,v in BS[n].items() if set(k.split(','))<=want),None)
    if v is None: return None
    m=v['model'].split(':')[1]
    if m not in MD:
        o=json.load(open(A+f'models/{m}.json')); t=(o.get('textures') or {}).get('palette'); q=o
        while 'mesh' not in q and 'triangles' not in q and 'parent' in q and 'yeepmod' in q['parent']: q=json.load(open(A+'models/'+q['parent'].split(':')[1]+'.json')); t=t or (q.get('textures') or {}).get('palette')
        if 'mesh' in q:
            cells,ls=M[q['mesh']]; P,U=ls[q['part']]; P=P-cells[q['part']]
            if q.get('mode')=='beam': P=np.stack([1-P[...,1],P[...,0],P[...,2]],-1)
            if q.get('mode')=='plate': P=np.stack([P[...,0],1-P[...,2],P[...,1]],-1)
        elif q.get('triangles'): a=np.array(q['triangles'],'f4').reshape(-1,3,5)[:,[0,1,2,2]]; P,U=a[...,:3],a[...,3:]
        else: P=np.zeros((0,4,3),'f4'); U=np.zeros((0,4,2),'f4')
        if len(P): i=tex(t or 'yeepmod:block/palette'); uv=U.mean(1); c=i[(uv[:,1]*i.shape[0]).astype(int).clip(0,i.shape[0]-1),(uv[:,0]*i.shape[1]).astype(int).clip(0,i.shape[1]-1)].astype('f4')/255
        else: c=np.zeros((0,3),'f4')
        MD[m]=(P,c)
    P,c=MD[m]; y=v.get('y',0); x,z=P[...,0]-.5,P[...,2]-.5; x,z={0:(x,z),90:(-z,x),180:(-x,-z),270:(z,-x)}[y]; return np.stack([x+.5,P[...,1],z+.5],-1),c
CUB={'grass_block':(54,86,64),'dirt':(88,70,55),'coarse_dirt':(78,58,34),'stone':(92,92,98),'moss_block':(68,100,60),'bedrock':(40,40,40),'coal_ore':(60,60,65),'iron_ore':(150,120,100),'copper_ore':(170,110,80),'clay':(150,140,140),'mossy_cobblestone':(62,82,66),'deepslate':(66,54,92),'tuff':(98,82,118),'mycelium':(124,86,134),'deepslate_coal_ore':(50,45,65),'deepslate_iron_ore':(150,120,110),'deepslate_copper_ore':(170,110,90),'sandstone':(150,126,82),'clay':(154,134,108),'dirt_path':(150,120,75),'oak_sign':(160,130,80)}
isc=np.array([p.startswith('minecraft:') and p!='minecraft:air' and ':light' not in p for p in pal]); full=isc[W]; Q=[];C=[]
F=[((0,1,0),[(0,1,0),(0,1,1),(1,1,1),(1,1,0)],1.),((0,-1,0),[(0,0,0),(1,0,0),(1,0,1),(0,0,1)],.5),((1,0,0),[(1,0,0),(1,1,0),(1,1,1),(1,0,1)],1),((-1,0,0),[(0,0,0),(0,0,1),(0,1,1),(0,1,0)],1),((0,0,1),[(0,0,1),(1,0,1),(1,1,1),(0,1,1)],1),((0,0,-1),[(0,0,0),(0,1,0),(1,1,0),(1,0,0)],1)]
pc=np.array([[z/255 for z in CUB.get(re.sub(r'\[.*','',p)[10:],(200,0,200))] for p in pal],'f4'); pad=np.pad(full,1)
for (dx,dy,dz),v,_ in F:
    e=full&~pad[1+dy:pad.shape[0]-1+dy,1+dz:pad.shape[1]-1+dz,1+dx:pad.shape[2]-1+dx]; y,z,x=np.where(e); o=np.stack([x-R,y-64,z-R],1).astype('f4'); Q.append(o[:,None]+np.array(v,'f4')); C.append(pc[W[y,z,x]])
y,z,x=np.where((W>0)&~full); 
for i in np.unique(W[y,z,x]):
    s=W[y,z,x]==i; r=model(pal[i])
    if r is None or not len(r[0]): 
        continue
    o=np.stack([x[s]-R,y[s]-64,z[s]-R],1).astype('f4'); Q.append((o[:,None,None]+r[0]).reshape(-1,4,3)); C.append(np.tile(r[1],(len(o),1)))
for n_,A_,at_,_ in pickle.load(open('disp.pkl','rb'))[0]:
    r=model(f'yeepmod:{n_}[facing=south,part=0]'); Q.append((r[0]@A_[:,:3].T+A_[:,3]+at_)); C.append(r[1])
Q=np.concatenate(Q).astype('f4');C=np.concatenate(C).astype('f4'); print('quads',len(Q))
T=Q[:,[0,1,2,0,2,3]].reshape(-1,3); cc=np.repeat(C,6,0); del Q,C; ctx=moderngl.create_standalone_context(backend='egl')
pr=ctx.program(vertex_shader='#version 330\nuniform mat4 m;in vec3 p;in vec3 c;out vec3 w,k;void main(){gl_Position=m*vec4(p,1);w=p;k=c;}',fragment_shader='#version 330\nuniform vec3 e;uniform float fog;in vec3 w,k;out vec4 o;void main(){vec3 n=normalize(cross(dFdx(w),dFdy(w)));if(dot(n,w-e)>0.)n=-n;float l=.62+.30*n.y+.22*max(dot(n,normalize(vec3(.5,.6,.7))),0.);vec3 c=pow(k,vec3(.9))*l*1.35;float d=length(w-e);o=vec4(mix(c,vec3(.47,.72,.94),clamp(1.-exp(-d*fog),0.,1.)),1);}')
va=ctx.vertex_array(pr,[(ctx.buffer(T.tobytes()),'3f','p'),(ctx.buffer(cc.tobytes()),'3f','c')])
def shot(eye,at,out,fov=60,fog=.0012,S=(1200,675)):
    eye,at=np.array(eye,float),np.array(at,float); f=at-eye; f/=np.linalg.norm(f); s=np.cross(f,[0,1,0]); s/=np.linalg.norm(s); u=np.cross(s,f); V=np.eye(4); V[0,:3]=s;V[1,:3]=u;V[2,:3]=-f; V[:3,3]=-V[:3,:3]@eye; n,fa=.1,2500; t=1/math.tan(math.radians(fov)/2); P=np.zeros((4,4)); P[0,0]=t/(S[0]/S[1]);P[1,1]=t;P[2,2]=(fa+n)/(n-fa);P[2,3]=2*fa*n/(n-fa);P[3,2]=-1
    fb=ctx.framebuffer([ctx.texture((S[0]*2,S[1]*2),4)],ctx.depth_renderbuffer((S[0]*2,S[1]*2))); fb.use(); ctx.enable(moderngl.DEPTH_TEST); fb.clear(.47,.72,.94,1,depth=1); pr['m'].write((P@V).T.astype('f4').tobytes()); pr['e'].value=tuple(eye); pr['fog'].value=fog; va.render()
    i=np.frombuffer(fb.color_attachments[0].read(),'u1').reshape(S[1]*2,S[0]*2,4)[::-1]; cv2.imwrite(out,cv2.resize(i[...,[2,1,0]],S,interpolation=cv2.INTER_AREA))
shot((330,330,560),(-60,70,-120),'v1.png',62,.0008); shot((34,122,42),(-2,100,-2),'v2.png',62,.0022); shot((0,102.6,25),(0,101,-6),'v3.png',75,.006); shot((6,102.4,24),(-14,99.4,46),'v4.png',70,.0028)
g=[cv2.imread(f'v{i}.png') for i in (1,2,3,4)]; cv2.imwrite('map.png',np.vstack([np.hstack(g[:2]),np.hstack(g[2:])]))

RM=json.load(open('rooms.json')); rv=np.random.default_rng(1); solid=isc[W]|(W>0)
sel=['BearArena2','cavern_b0_treasure_frogSwamp','cavern_b0_treasure_parkour','cavern_b0_treasure_keyPuzzle','cavern_b1_treasure_sharkArena','cavern_b1_treasure_keycard','cavern_b1_treasure_squid','cavern_b1_entrance']; g=[]
for n in sel:
    c=np.array(RM[n]); best=None; at=lambda q:solid[int(np.clip(q[1]+64,0,383)),int(np.clip(q[2]+R,0,2*R-1)),int(np.clip(q[0]+R,0,2*R-1))]; ce=[c[0],c[1]+2.5,c[2]]
    for _ in range(9000):
        q=np.array(ce)+rv.normal(size=3)*[17,3.5,17]+[0,4,0]
        if at(q) or at(q+[1,0,0]) or at(q-[1,0,0]) or at(q+[0,0,1]) or at(q-[0,0,1]): continue
        d=np.linalg.norm(q-ce); free=0
        for s in np.linspace(0,1,int(d*2)+2)[1:]:
            if at(q+(np.array(ce)-q)*s): break
            free=s*d
        if best is None or free>best[0]: best=(free,q)
    shot(best[1],ce,'c.png',88,.004,(1000,562)); im=cv2.imread('c.png'); cv2.putText(im,{'BearArena2':'Bear fight room','cavern_b0_treasure_frogSwamp':'Frog swamp','cavern_b0_treasure_parkour':'Parkour treasure','cavern_b0_treasure_keyPuzzle':'Key puzzle','cavern_b1_treasure_sharkArena':'Shark arena','cavern_b1_treasure_keycard':'Keycard room','cavern_b1_treasure_squid':'Squid treasure','cavern_b1_entrance':'Mushroom caves entrance'}[n],(14,36),0,1,(255,255,255),2,cv2.LINE_AA); g.append(im)
cv2.imwrite('caves.png',np.vstack([np.hstack(g[k:k+2]) for k in range(0,8,2)]))
