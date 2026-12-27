# Go Deep's own items: models, icons, held poses -> res4/, items.json
import re,os,json,pickle,struct,math,shutil,collections,numpy as np,cv2
S_=open('allblocks.py').read(); pre=S_.split("# plants use the game's own lighter")[0].replace('res3','res4')
exec(pre.replace("G={'gd':pickle.load(open(XD+'gd.pkl','rb')),'y':pickle.load(open(XD+'y.pkl','rb'))}","G={}"))
exec('flat={}; sheets={}\ndef sheet('+S_.split('def sheet(')[1].split("# --------------------------------------------------------------- which blocks")[0].replace("'all_flat'","'item_flat'").replace("all_flat.png","item_flat.png").replace("'sheet_%d'","'item_sheet_%d'"))
exec('def quads('+S_.split('def quads(')[1].split('rnd=lambda')[0])
exec('def finish('+S_.split('def finish(')[1].split('def cellof(')[0])
os.makedirs(A+'models/item')
def place(key,uv,info):
    if key[0]=='c': i=len(TS)+CS.index(key); q=np.full((len(uv),2),.5)
    else: i=TS.index(key); q=np.clip(uv-np.floor(uv.mean(0)),.01,.99); q[:,1]=1-q[:,1]
    return (q+[i%NS,i//NS])/NS
W='/mnt/user-data/uploads/Go Deep/Minecraft mod/work/'
P,M,X=pickle.load(open(W+'items_gd.pkl','rb')); P2,M2,X2=pickle.load(open(W+'items_gd2.pkl','rb')); P={**P,**P2}; M={**M2,**M}; X={**X2,**X}
for x in X.values(): x['name']=x['name'].replace('Opaque_Atlas','Opaque'); 
for ps in P.values():
    for o in ps: o['R']=np.eye(4)
G['gd']=(P,M,X); I={d['key']:d for d in pickle.load(open('/home/claude/it/gd.pkl','rb'))['ItemManager']['itemDatasRaw']}
CUT={'armor_bronze_head':'Bronze Helmet','resource_concrete':'Concrete','resource_gunpowder':'Gunpowder','resource_ingot_steel':'Steel Ingot','resource_lime':'Lime','resource_nugget_bronze':'Bronze Nugget','resource_nugget_steel':'Steel Nugget','resource_ore_steel':'Steel Ore','resource_quartz':'Quartz','resource_sparkPowder':'Spark Powder'}
rx=lambda a:np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]]); ry=lambda a:np.array([[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]]); rz=lambda a:np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]]); d2=math.radians
def euler(R):
    y=math.asin(max(-1,min(1,R[0,2]))); return [round(math.degrees(v),2) for v in (math.atan2(-R[1,2],R[2,2]),y,math.atan2(-R[0,1],R[0,0]))]
def t(R,s,c=None,extra=(0,0,0)):       # c = the point that ends up in the middle
    m=np.zeros(3) if c is None else -(R@(c-.5))*s*16
    return {'rotation':euler(R),'translation':[round(float(a+b),3) for a,b in zip(m,extra)],'scale':[round(float(s),4)]*3}
ALL=set()
for k_ in [*I,*CUT]:
    if k_ in P: ALL|={a for a,_,_ in prefab('gd',P[k_])}
TS=sorted((k for k in ALL if k[0]=='t'),key=str); CS=sorted(k for k in ALL if k[0]=='c'); NS=8 if len(TS)<=64 else 16; print('textures',len(TS),'colours',len(CS))
for k_ in CS: flat.setdefault(k_,len(flat))
WEAR={'playerHead'}; out=[]; prev=[]
snake=lambda s: re.sub(r'(?<=[a-z0-9])(?=[A-Z])','_',s).lower()
for k in [*[k for k in I if k not in('blockItem','cosmeticItem','stackItem')],*CUT]:
    raw=prefab('gd',P[k])
    if not raw: print('no model',k); continue
    v=np.concatenate([p for _,p,_ in raw])/2; lo,hi=v.min(0),v.max(0); e=hi-lo; K=1/e.max()     # metres, z towards you
    far=np.abs(v).max()>e.max()*1.3; o_=(lo+hi)/2 if far or (min(e)/e.max()>.55 and not re.search('bucket|radio',k)) else 0        # models kept far from their origin come back to the middle: the game only moves an icon 5 blocks at most
    raw=[(a,(p/2-o_)*K+.5,u) for a,p,u in raw]; fs=finish(raw,False); tx='item_sheet'; n='gd_item_'+snake(k)
    allp=np.concatenate([p for _,p,_ in fs]); c=(allp.min(0)+allp.max(0))/2
    ax=int(e.argmax()); mid=sorted(e)[1]; long_=mid/e.max()<.62 or re.search('pickaxe|craftingHammer',k) is not None
    f=np.array([I[k]['displayLocalForward'][a] for a in 'xyz']) if k in I else np.array([0,0,1.]); u=np.array([I[k]['displayLocalUp'][a] for a in 'xyz']) if k in I else np.array([0,1.,0]); f=f*[1,1,-1]; u=u*[1,1,-1]
    chunky=min(e)/e.max()>.55
    if chunky: R=rx(d2(30))@ry(d2(225))
    else:
        if e.argmin()==1 and not long_ and mid/e.max()>.4: R=rx(d2(40))@ry(d2(225))      # flat things: seen from above
        else:
            if long_ or e.argmin()!=2: f=np.eye(3)[int(e.argmin())]*(1 if f[int(e.argmin())]>=0 else -1)
            if e.argmin()==1: f=np.array([0,1.,0]); u=np.array([1.,0,0])
            u=u-f*(u@f); u=u/np.linalg.norm(u); R=np.stack([np.cross(u,f),u,f])
            if long_:
                a=R@np.eye(3)[ax]*(1 if abs(allp[:,ax].max()-.5)>abs(allp[:,ax].min()-.5) else -1); g=math.atan2(a[1],a[0]); R=rz(d2(45)-g)@R          # tip to the top right
                if np.linalg.det(R)<0: raise 1
            R=rx(d2(12))@ry(d2(-18))@R if not long_ else ry(d2(-14))@R
    q=(allp-c)@R.T; gs=.92/max(np.ptp(q[:,0]),np.ptp(q[:,1])); q0=(q.max(0)+q.min(0))/2; gui=t(R,gs,c,(-q0[0]*gs*16,-q0[1]*gs*16,0))
    H=min(1.7/e.max(),max(1.5,.4/e.max()))/K; H=min(H,3.9); grip=c if far or (chunky and not re.search('bucket|radio',k)) else None
    blade=ax==1 and long_
    third=t(rx(d2(35 if blade else 90)),H,grip,(0,1,1) if not blade else (0,2,.5)); first=t(rx(d2(-20)) if blade else np.eye(3) if long_ else rx(d2(10))@ry(d2(25)),H*.75,grip,(0,3.2,0) if not blade else (0,1.5,0))
    fr=t(R if not chunky else np.eye(3),gs*.75,c); dsp={'gui':gui,'ground':t(np.eye(3),H*.55,c,(0,3,0)),'fixed':fr,'thirdperson_righthand':third,'firstperson_righthand':first}
    if k in WEAR: dsp['head']=t(np.eye(3),1.02/((allp.max(0)-allp.min(0))[0]),c,(0,1.5,0))
    for q_ in dsp.values(): assert max(map(abs,q_['translation']))<=80 and max(q_['scale'])<=4,(k,dsp)
    assert np.abs(allp).max()<31,k
    store(n,[quads(fs,None)],[(0,0,0)])
    D({'fabric:type':'yeepmod:part','mesh':n,'part':-1,'textures':{'palette':'yeepmod:block/'+tx,'particle':'yeepmod:block/'+tx},'display':dsp},f'models/item/{n}.json'); D({'model':{'type':'minecraft:model','model':f'yeepmod:item/{n}'}},f'items/{n}.json')
    d=I.get(k,{}); out.append(dict(key=k,id=n,title=d.get('displayName') or CUT[k],stack=d.get('isStackable',1 if k.startswith('resource') else 0),dur=d.get('maxDurability',1000 if 'armor' in k else 0),snd=d.get('soundMaterialType',0),fuel=d.get('combustableFuelAmount',0))); prev.append((n,out[-1]['title'],fs,R,third))
# the rope between zipline anchors: a hidden block, one block of cord along x
sk=next(a for a,_,_ in prefab('gd',P['resource_string'])); r_=.045; ring=[(.5+r_*math.cos(d2(45*i+22.5)),.5+r_*math.sin(d2(45*i+22.5))) for i in range(8)]; cord=[]
for i in range(8):
    (y0,z0),(y1,z1)=ring[i],ring[(i+1)%8]; cord.append((sk,np.array([[0,y0,z0],[0,y1,z1],[1,y1,z1],[1,y0,z0]])[::-1],np.array([[.3,.3],[.3,.35],[.6,.35],[.6,.3]])))
cn_='gd_zipline_cord'; store(cn_,[quads(cord,None)],[(0,0,0)]); T_={'palette':'yeepmod:block/item_sheet','particle':'yeepmod:block/item_sheet'}
D({'fabric:type':'yeepmod:part','mesh':cn_,'part':0,'textures':T_},f'models/block/{cn_}_0.json'); D({'fabric:type':'yeepmod:part','mesh':cn_,'part':-1,'textures':T_},f'models/block/{cn_}_item.json'); D({'model':{'type':'minecraft:model','model':f'yeepmod:block/{cn_}_item'}},f'items/{cn_}.json')
D({'variants':{f'facing={f},part={k}':{'model':f'yeepmod:block/{cn_}_0',**({'y':y} if y else {})} for f,y in (('south',0),('west',90),('north',180),('east',270)) for k in (0,1)}},f'blockstates/{cn_}.json')
# growing wheat: the game's flat cards with its see-through stalk pictures
P_,M_,X_=pickle.load(open(XD+'gd.pkl','rb')); G['w']=(P_,M_,X_)
for i,s in ((1,'sprouts'),(2,'grown')):
    ps=P_[f'Blocks/farming/crop_wheat/crop_wheat_{s}']
    for o in ps: o['R']=np.eye(4)
    G['gd']=G['w']; fs=[(k,p+.5,u) for k,p,u in prefab('gd',ps)]; k_,=({k for k,_,_ in fs}); z=[]
    for _,p,u in fs:
        q=np.c_[np.clip(u[:,0],.001,.999),1-np.clip(u[:,1],.001,.999)]
        for j in range(1,len(p)-1,2): ix=[0,j,j+1,min(j+2,len(p)-1)]; z.append(np.c_[(p[ix]*1024).round(),(q[ix]*65535).round()])
    # every card shows from both sides: keep one of each triangle, then add its mirror image
    tri={}
    for q in z:
        for t_ in ((0,1,2),(0,2,3)):
            w=q[list(t_)]
            if np.linalg.norm(np.cross(w[1,:3]-w[0,:3],w[2,:3]-w[0,:3]))>1: tri.setdefault(tuple(sorted(tuple(r_[:3]) for r_ in w)),w)
    z=[w[[*o,o[-1]]] for w in tri.values() for o in ((0,1,2),(2,1,0))]; print('wheat',i,'triangles',len(tri),'drawn',len(z))
    store(f'gd_wheat_{i}',[np.array(z)],[(0,0,0)]); cv2.imwrite(A+f'textures/block/wheat{i}.png',tile(k_,256)[...,[2,1,0,3]])
    D({'fabric:type':'yeepmod:part','mesh':f'gd_wheat_{i}','part':0,'textures':{'palette':f'yeepmod:block/wheat{i}','particle':'minecraft:block/'+('moss_block','hay_block_side')[i-1]}},f'models/block/wheat_crop{i}_0.json')
im=np.zeros((1024,1024,4),'u1'); im[...,3]=255; g_=1024//NS
for i,k in enumerate(TS): im[i//NS*g_:i//NS*g_+g_,i%NS*g_:i%NS*g_+g_]=tile(k,g_)
for i,k in enumerate(CS): i+=len(TS); im[i//NS*g_:i//NS*g_+g_,i%NS*g_:i%NS*g_+g_,:3]=k[1]
cv2.imwrite(A+'textures/block/item_sheet.png',im[...,[2,1,0,3]])
with open(OUT+'/godeep_item_meshes.bin','wb') as f:
    f.write(struct.pack('>i',len(INDEX)))
    for (n,parts,cn),b in zip(INDEX,BIN):
        e=n.encode(); f.write(struct.pack('>H',len(e))+e+struct.pack('>HH',len(parts),len(cn))); f.write(b''.join(struct.pack('>bbb',*map(int,q)) for q in parts)); f.write(struct.pack('>%di'%len(cn),*cn)+b)
json.dump(out,open('items.json','w')); print(len(out),'items',os.path.getsize(OUT+'/godeep_item_meshes.bin')/1e6,'MB',len(sheets),'sheets')
# contact sheet
C={}; ims=[]
def col(k):
    if k[0]=='c': return np.array(k[1],float)
    if k not in C: z=tile(k,32); C[k]=z[...,:3][z[...,3]>0].mean(0)
    return C[k]
for n,ti,fs,R,th in prev:
    row=[]
    for Q in (R,):
        S=150; im=np.full((S*2,S*2,3),70,'u1'); PP=[p@Q.T for _,p,_ in fs]; q=np.concatenate(PP); s=S*1.8/max(np.ptp(q[:,0]),np.ptp(q[:,1])); m=(q.max(0)+q.min(0))/2
        for i in np.argsort([p[:,2].mean() for p in PP]):
            p=PP[i]; w=np.cross(p[1]-p[0],p[2]-p[0]); w/=max(1e-9,np.linalg.norm(w))
            if w[2]<0 and fs[i][0][0]=='c': continue
            cv2.fillPoly(im,[np.stack([(p[:,0]-m[0])*s+S,S-(p[:,1]-m[1])*s],1).round().astype(int)],tuple((col(fs[i][0])*(.72+.2*w[1]+.12*w[2])).clip(0,255)[::-1]),cv2.LINE_AA)
        im=cv2.resize(im,(S,S),interpolation=cv2.INTER_AREA); cv2.putText(im,ti[:22],(2,146),0,.36,(255,255,255),1,cv2.LINE_AA); ims.append(im)
while len(ims)%12: ims.append(np.zeros((150,150,3),'u1'))
cv2.imwrite('/home/claude/it/sheet.png',np.vstack([np.hstack(ims[i:i+12]) for i in range(0,len(ims),12)]))
