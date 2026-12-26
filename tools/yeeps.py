# Yeeps props, extra wood shapes for every colour, and upright versions of the building shapes
import json,os,re,shutil,pickle,math,sys,numpy as np
exec(open('conv.py').read().split("def disp(")[1].split("reg=[]")[0].join(['def disp(','']))
Y='/home/claude/ym/assets/yeepmod/'; OUT='/home/claude/b/res2'; shutil.rmtree(OUT,ignore_errors=True); A=OUT+'/assets/yeepmod/'
for d in ['models/block','models/shape','blockstates','items']: os.makedirs(A+d)
os.makedirs(OUT+'/data/yeepmod/loot_table/blocks')
R=pickle.load(open('/home/claude/w/yeeps.pkl','rb')); lang=json.load(open(Y+'lang/en_us.json'))
cols=[k[14:-13] for k in lang if k.startswith('block.') and k.endswith('_wooden_block')]
D=lambda o,p: json.dump(o,open(A+p,'w'),separators=(',',':'))
rnd=lambda T,U:[[round(float(z),4) for a,b in zip(x,y) for z in (*a,*b)] for x,y in zip(T,U)]
def mesh(names,n=None):
    T=[];U=[]
    for m in names:
        m=R[m]; i=np.concatenate(m['subs']).reshape(-1,3)[:,::-1]; T.append((m['v']*[2,2,-2])[i]); u=m['uv']
        U.append((np.stack([u[:,0],1-u[:,1]],1) if u is not None else np.full((len(m['v']),2),.5))[i])
    t=np.concatenate(T).astype(float);u=np.clip(np.concatenate(U),.002,.998); lo,hi=t.reshape(-1,3).min(0),t.reshape(-1,3).max(0)
    if n is None: n=[max(1,min(2,int(s+.6))) for s in hi-lo]
    c=(lo+hi)/2; t[...,0]+=n[0]/2-c[0]; t[...,1]-=lo[1]; t[...,2]+=1-n[2]/2-c[2]      # depth runs away from the player
    return t,u,n
def boxes(P,simple):
    v=P.reshape(-1,3)
    if simple:
        a=np.floor(np.clip(v.min(0),0,1)*16).astype(int);b=np.ceil(np.clip(v.max(0),0,1)*16).astype(int)
        for k in range(3):
            if b[k]-a[k]<2: a[k]=max(0,min(14,a[k]-1)); b[k]=a[k]+2
        return ','.join(map(str,[*a,*b]))
def columns(t,c):           # collision for solid shapes: height of each 4x4 column
    o=[]
    for i in range(4):
        for j in range(4):
            x,z=c[0]+(i+.5)/4,c[2]+(j+.5)/4; a,b,d=t[:,0],t[:,1],t[:,2]
            w=(b[:,2]-d[:,2])*(a[:,0]-d[:,0])+(d[:,0]-b[:,0])*(a[:,2]-d[:,2]); w=np.where(abs(w)<1e-9,np.nan,w)
            l=((b[:,2]-d[:,2])*(x-d[:,0])+(d[:,0]-b[:,0])*(z-d[:,2]))/w; m=((d[:,2]-a[:,2])*(x-d[:,0])+(a[:,0]-d[:,0])*(z-d[:,2]))/w; k=1-l-m
            ok=(l>=-1e-6)&(m>=-1e-6)&(k>=-1e-6); h=np.max((l*a[:,1]+m*b[:,1]+k*d[:,1])[ok],initial=0)
            h=round(min(1,max(0,h-c[1]))*16)
            if h>0: o.append([i*4,0,j*4,i*4+4,h,j*4+4])
    for ax in (0,2):        # merge neighbours of equal height
        o.sort(key=lambda b:(b[2-ax],b[ax])); r=[]
        for b in o:
            if r and r[-1][ax+3]==b[ax] and r[-1][4]==b[4] and r[-1][2-ax]==b[2-ax] and r[-1][5-ax]==b[5-ax]: r[-1][ax+3]=b[ax+3]
            else: r.append(b)
        o=r
    return ' '.join(','.join(map(str,b)) for b in o)
def split(t,n):
    c=np.stack([np.clip(np.floor(t[...,k].mean(1)),0,n[k]-1) for k in(0,1)]+[np.clip(np.floor(t[...,2].mean(1)),1-n[2],0)],1).astype(int)
    parts=sorted([(x,y,z) for x in range(n[0]) for y in range(n[1]) for z in range(1-n[2],1)],key=lambda q:(q!=(0,0,0),q[1],-q[2],q[0]))
    return c,parts
FY=[('south',0),('west',90),('north',180),('east',270)]
def state(name,model,k,up=None):
    vs={}
    for f,y in FY:
        for i in range(8):
            for u in ([0,1] if up else [None]):
                m={'model':f'yeepmod:block/{model}_{"up_" if u else ""}{i if i<k else 0}'}
                if y: m['y']=y
                vs[f'facing={f},part={i}'+('' if u is None else f',upright={"true" if u else "false"}')]=m
    D({'variants':vs},f'blockstates/{name}.json')
def loot(name): json.dump({"type":"minecraft:block","pools":[{"rolls":1.0,"condition":{"type":"minecraft:match_block","blocks":f"yeepmod:{name}","state":{"part":"0"}},"entries":[{"type":"minecraft:item","name":f"yeepmod:{name}"}]}]},open(OUT+f'/data/yeepmod/loot_table/blocks/{name}.json','w'))
tx={'palette':'yeepmod:block/palette','particle':'yeepmod:block/palette'}
reg=[];tilt={}; prev=[]
ROT={'beam':(lambda c:(-c[1],c[0],c[2]),lambda p:np.stack([1-p[...,1],p[...,0],p[...,2]],-1)),
     'plate':(lambda c:(c[0],-c[2],c[1]),lambda p:np.stack([p[...,0],1-p[...,2],p[...,1]],-1))}
def upright(shape,flat,kind,load,dx=0):
    """write shape/<shape>_up_i.json and remember the upright collision spec"""
    cell,p0=ROT[kind]; out=[]; pt=lambda p:p0(p)+np.array([dx,0,0])
    for i,s in enumerate(flat.split(';')):
        c,b=s.split(':'); c=tuple(map(int,c.split(','))); q=cell(c); o,tris=load(i)
        a=np.array(tris,float).reshape(-1,3,5)
        if len(a): a[...,:3]=pt(a[...,:3]+np.array(c))-np.array(q)
        o={**o,'triangles':[[round(float(v),4) for v in r] for r in a.reshape(-1,15)]}; o.pop('display',None); D(o,f'models/shape/{shape}_up_{i}.json')
        nb=[]
        for x in b.split():
            v=pt(np.array(list(map(float,x.split(',')))).reshape(2,3)/16+np.array(c))-np.array(q); v=(np.sort(v,0)*16).round().astype(int); nb.append(','.join(map(str,v.reshape(-1))))
        out.append(','.join(map(str,q))+':'+' '.join(nb))
    tilt[flat]=(';'.join(out),kind)
# --- extra wood shapes
S={'stair':('1x1_halfSlab_stair',[1,1,1],0),'quarter_slab':('1x1_slab4_wooden',[1,1,1],'plate'),'three_quarter_slab':('1x1_threeFourths',[1,1,1],'plate'),'slope_1x1':('1x1_slope_wooden',[1,1,1],0),
   'slope_corner_in':('1x1_slope_cornerIn_wooden',[1,1,1],0),'slope_corner_out':('1x1_slope_cornerOut_wooden',[1,1,1],0),'stair_1x4':('1x4_halfSlab_stair',[4,1,1],'beam'),'2x4':('2x4_wooden',[4,1,2],'plate'),'2x2x2':('2x2x2_wooden',[2,2,2],0)}
for s,(m,n,k) in S.items():
    t,_,n=mesh([m],n); u=np.full(t.shape[:2]+(2,),.5); c,parts=split(t,n); spec=[]; w=t.reshape(-1,3)
    for i,q in enumerate(parts):
        o=(c==q).all(1); D({'fabric:type':'yeepmod:mesh','textures':tx,'triangles':rnd(t[o]-np.array(q),u[o])},f'models/shape/{s}_{i}.json'); spec.append(','.join(map(str,q))+':'+columns(t,q))
    D({'fabric:type':'yeepmod:mesh','textures':tx,'triangles':rnd(t,u),'display':disp(w.max(0)-w.min(0),(w.max(0)+w.min(0))/2)},f'models/shape/{s}_item.json'); spec=';'.join(spec)
    if k: upright(s,spec,k,lambda i:(lambda o:(o,o['triangles']))(json.load(open(A+f'models/shape/{s}_{i}.json'))))
    prev.append((s,t,u,None))
    for col in cols:
        nm=f'{col}_wooden_{s}'; T={'palette':f'yeepmod:block/{col}_wooden_block','particle':f'yeepmod:block/{col}_wooden_block'}
        for x in [*range(len(parts)),'item']+([f'up_{i}' for i in range(len(parts))] if k else []): D({'parent':f'yeepmod:shape/{s}_{x}','textures':T},f'models/block/{nm}_{x}.json')
        D({'model':{'type':'minecraft:model','model':f'yeepmod:block/{nm}_item'}},f'items/{nm}.json'); state(nm,nm,len(parts),k); loot(nm); reg.append((nm,'wood',2,0,'shape',len(parts),spec,'W'))
# --- upright versions of the shapes that were already there
spec={l.split('|')[1]:l.rstrip('\n').split('|')[3] for l in open('specs.txt')}
for s,k in {'1x2':'beam','1x4':'beam','1x8':'beam','2x2':'plate','slab':'plate'}.items():
    f=spec['red_wooden_'+s]; upright(s,f,k,lambda i:(lambda o:(o,o['triangles']))(json.load(open(Y+f'models/shape/{s}_{i}.json')))); np_=len(f.split(';'))
    for col in cols:
        nm=f'{col}_wooden_{s}'; T={'palette':f'yeepmod:block/{col}_wooden_block','particle':f'yeepmod:block/{col}_wooden_block'}
        for i in range(np_): D({'parent':f'yeepmod:shape/{s}_up_{i}','textures':T},f'models/block/{nm}_up_{i}.json')
        state(nm,nm,np_,1)
for s in ('1x1','1x2','1x4','1x8'):
    nm='wood_post_'+s; f=spec[nm]; bs=json.load(open(Y+f'blockstates/{nm}.json'))['variants']; k=len(f.split(';'))
    def load(i):
        o=json.load(open(Y+'models/'+bs[f'facing=south,part={i}']['model'].split(':')[1]+'.json')); assert 'triangles' in o,(nm,o.keys()); return o,o['triangles']
    upright(nm,f,'beam',load,-5/16)      # stand posts in the middle of the block
    for i in range(k): D({'parent':f'yeepmod:shape/{nm}_up_{i}'},f'models/block/{nm}_up_{i}.json')
    vs={}
    for q,m in bs.items():
        vs[q+',upright=false']=m; i=int(q.split('part=')[1]); vs[q+',upright=true']={**m,'model':f'yeepmod:block/{nm}_up_{i if i<k else 0}'}
    D({'variants':vs},f'blockstates/{nm}.json')
# --- props
P='''speaker|1x1_speaker|Speaker|wood|0|JP
target_block|1x1_targetBlock|Target Block|wood|0|rwP
stuffed_present|2x2_stuffedPresent|Stuffed Present|wool|0|rrrsswww
drum|1x1_drum|Drum|wood|0|pLwP
snare_drum|1x1_woodenDrum_snare|Snare Drum|wood|0|LwP
crt_tv|2x2x1_crtTV_base|CRT TV|metal|0|GRIII
cake_block|2x2_cake_Full|Birthday Cake|wool|0|Cp
space_crate|2x2x2_spaceCrate|Space Crate|metal|0|KII
pet_bed|1x1_petBed|Pet Bed|wood|0|PPPw
sink|1x1_sink|Sink|metal|0|IIB
shoe_rack|1x2_shoeRack|Shoe Rack|wood|0|PPSS
question_mark|2x2_questionMark|Question Mark|metal|0|rrk
exclamation_mark|2x1_exclamationMark|Exclamation Mark|metal|0|rk
forbidden_cheese|2x2_forbidden_cheese|Forbidden Cheese|wool|0|yyM
forbidden_lemon|1x2_forbidden_lemon|Forbidden Lemon|wool|0|yyU
forbidden_frog|1x1_forbidden_frog|Forbidden Frog|wool|0|ggr
health_pack|1x1_healthPack_big|Health Pack|metal|0|wwgA
ammo_crate|1x1_ammoCrate|Ammo Crate|metal|0|KIX
token_crate|1x1_tokenCrate|Token Crate|wood|0|KPr
trophy_100k|1x1x1_trophy_100k|100K Trophy|metal|0|rrO
beaker|1x1_beaker|Beaker|glass|0|GGB
test_tubes|1x1_testTubes|Test Tubes|glass|0|GGS
dumbbell|1x1_dumbBell|Dumbbell|metal|0|IIS
spray_cans|1x1_sprayCan|Spray Cans|metal|0|Irgb
red_eyed_gnome|1x1x2_redEyedGnome+1x1x2_redEyedGnome_hat|Red-Eyed Gnome|wood|0|crrw
stuffed_pumpkin|2x2_stuffedPumpkin|Stuffed Pumpkin|wool|0|Dww
mistletoe|1x1_mistletoe|Mistletoe|vegetation|0|gr
scaffold|1x1_scaffold|Scaffold|metal|0|IS
record_player|2x1_plushRecordPlayer|Record Player|metal|0|OIP
cog|2x2_cog|Cog|metal|0|III
landmine|1x1_landmine|Landmine|metal|0|IIR
oxygen_tanks|2x2x2_oxygenTanks|Oxygen Tanks|metal|0|IIIB
vent|1x1_vent|Vent|metal|0|IIk
spring_pad|2x2_springPad|Spring Pad|metal|0|II#
cauldron_pot|2x2x2_cauldron|Cauldron|metal|0|Q'''.split('\n')
titles={}; craft={}
for l in P:
    nm,m,ti,snd,li,cr=l.split('|'); t,u,n=mesh(m.split('+')); c,parts=split(t,n); sp=[]; w=t.reshape(-1,3)
    parts=[q for q in parts if (c==q).all(1).any() or q==(0,0,0)]
    for i,q in enumerate(parts):
        o=(c==q).all(1); a=t[o]-np.array(q); D({'fabric:type':'yeepmod:mesh','textures':tx,'triangles':rnd(a,u[o])},f'models/block/{nm}_{i}.json'); sp.append(','.join(map(str,q))+':'+(boxes(a,1) if o.any() else ''))
    D({'fabric:type':'yeepmod:mesh','textures':tx,'triangles':rnd(t,u),'display':disp(w.max(0)-w.min(0),(w.max(0)+w.min(0))/2)},f'models/block/{nm}_item.json')
    D({'model':{'type':'minecraft:model','model':f'yeepmod:block/{nm}_item'}},f'items/{nm}.json'); state(nm,nm,len(parts)); loot(nm)
    reg.append((nm,'vegetation' if snd=='wool' else snd,1,int(li),'shape',len(parts),';'.join(sp),'Y')); titles[nm]=ti; craft[nm]=cr; prev.append((nm,t,u,1)); assert len(parts)<=8
json.dump([reg,titles,craft,list(S)],open('reg2.json','w')); json.dump(tilt,open('tilt.json','w')); pickle.dump(prev,open('prev2.pkl','wb')); print(len(reg),'blocks',len(tilt),'tilting shapes'); [print(k[:60],'=>',v[0][:90],v[1]) for k,v in tilt.items()]

ours=[f'{c}_wooden_{s}' for c in cols for s in ['1x2','1x4','1x8','2x2','slab','quarter_slab','three_quarter_slab','stair_1x4','2x4']]+['wood_post_'+x for x in('1x1','1x2','1x4','1x8')]
al={**spec,**{r[0]:r[6] for r in reg},**{r[0]:r[5] for r in json.load(open('reg.json'))}}
print('clash',[n for n,v in al.items() if v in tilt and n not in ours])
