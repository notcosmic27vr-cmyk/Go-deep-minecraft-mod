
import pickle,struct,zlib,gzip,os,re,math,time,shutil,numpy as np
W,pal=pickle.load(open('w.pkl','rb')); VER='v6'; O=f'Go Deep Map {VER}'      # raise VER for every new map; shutil.rmtree(O,ignore_errors=True); RD=O+'/dimensions/minecraft/overworld/region'; os.makedirs(RD); os.makedirs(O+'/data/minecraft'); DV=4903
class L(list):
    def __init__(s,t,v): list.__init__(s,v); s.t=t
class Long(int): pass
class Byte(int): pass
class Dbl(float): pass
def tid(v): return 1 if isinstance(v,(Byte,bool)) else 4 if isinstance(v,Long) else 3 if isinstance(v,int) else 6 if isinstance(v,Dbl) else 5 if isinstance(v,float) else 8 if isinstance(v,str) else 9 if isinstance(v,list) else 10 if isinstance(v,dict) else 11 if v.dtype.str=='>i4' else 12
st=lambda s: struct.pack('>H',len(s.encode()))+s.encode()
def pay(v):
    t=tid(v)
    if t==10: return b''.join(bytes([tid(x)])+st(k)+pay(x) for k,x in v.items())+b'\0'
    if t==9: e=tid(v[0]) if len(v) else 0; return bytes([e])+struct.pack('>i',len(v))+b''.join(pay(x) for x in v)
    if t in(11,12): return struct.pack('>i',len(v))+v.tobytes()
    if t==8: return st(v)
    return struct.pack({1:'>b',3:'>i',4:'>q',5:'>f',6:'>d'}[t],v)
root=lambda d: b'\x0a\0\0'+pay(d)
def bs(s):
    n,_,p=s.partition('['); d={'Name':n}
    if p[:-1]: d['Properties']=dict(q.split('=') for q in p[:-1].split(','))
    return d
DISP,TEXT=pickle.load(open('disp.pkl','rb')); PAL=[bs(p) for p in pal]; R=126; regs={}
V=np.zeros((384,256,256),'i4'); V[:,2:2+252,2:2+252]=W                     # chunk aligned: covers -128..127
def chunk(cx,cz):
    c=np.zeros((384,16,16),'i4'); x0,z0=cx*16,cz*16
    if -8<=cx<8 and -8<=cz<8: c[:]=V[:,(cz+8)*16:(cz+8)*16+16,(cx+8)*16:(cx+8)*16+16]
    return c
want={(x,z) for x in range(-8,8) for z in range(-8,8)}
print('chunks',len(want))
for cx,cz in sorted(want):
        CH=chunk(cx,cz); secs=[]
        if not CH.any() and not(-8<=cx<8 and -8<=cz<8): continue
        for sy in range(-4,20):
            a=CH[(sy+4)*16:(sy+4)*16+16].reshape(-1); u,inv=np.unique(a,return_inverse=True); b={'palette':[PAL[i] for i in u]}
            if len(u)>1:
                bits=max(4,math.ceil(math.log2(len(u)))); per=64//bits; inv=inv.reshape(-1).astype('u8'); inv=np.concatenate([inv,np.zeros(-len(inv)%per,'u8')]).reshape(-1,per); b['data']=np.bitwise_or.reduce(inv<<(np.arange(per,dtype='u8')*np.uint64(bits)),1).astype('>i8') if 0 else (np.bitwise_or.reduce(inv<<(np.arange(per,dtype='u8')*np.uint64(bits)),axis=1)).astype('>u8').view('>i8')
            secs.append({'Y':Byte(sy),'block_states':b,'biomes':{'palette':['minecraft:plains']}})
        d={'DataVersion':DV,'xPos':cx,'yPos':-4,'zPos':cz,'Status':'minecraft:full','LastUpdate':Long(0),'InhabitedTime':Long(0),'isLightOn':Byte(0),'sections':secs,'block_entities':[],'structures':{'References':{},'starts':{}}}
        regs.setdefault((cx>>5,cz>>5),{})[(cx&31)+(cz&31)*32]=zlib.compress(root(d),6)
def write(D,regs):
    os.makedirs(D,exist_ok=True)
    for (rx,rz),ch in regs.items():
        loc=bytearray(4096); tm=bytearray(4096); body=b''; sec=2
        for i,z in sorted(ch.items()):
            q=struct.pack('>IB',len(z)+1,2)+z; q+=b'\0'*(-len(q)%4096); n=len(q)//4096; assert n<256; loc[i*4:i*4+4]=struct.pack('>I',sec<<8|n); tm[i*4:i*4+4]=struct.pack('>I',int(time.time())); body+=q; sec+=n
        open(f'{D}/r.{rx}.{rz}.mca','wb').write(bytes(loc)+bytes(tm)+body)
write(RD,regs); ents={}
def ent(id,at,**k):
    n=sum(len(q) for q in ents.values())+1; c=(math.floor(at[0])>>4,math.floor(at[2])>>4)
    ents.setdefault(c,[]).append({'id':id,'Pos':[Dbl(q) for q in at],'Motion':[Dbl(0)]*3,'Rotation':[float(k.pop('yaw',0)),0.],'UUID':np.array([0x60DEE9,0x4000,-2147483648,n],'>i4'),'Tags':['godeep_map'],**k})
for n,A,at,far in DISP:
    m=[float(q) for q in np.r_[A,[[0,0,0,1]]].reshape(-1)]; p=bs(pal[0])
    ent('minecraft:block_display',at,block_state={'Name':'yeepmod:'+n,'Properties':{'facing':'south','part':'0'}},transformation=m,view_range=100. if far else 3.,**({'brightness':{'sky':15,'block':0}} if far else {}))
for x,y,z,yaw,n in TEXT: ent('minecraft:text_display',(x,y-.13,z),yaw=yaw,text=str(n),background=0,billboard='fixed',shadow=Byte(0),view_range=1.)
er={}
for (cx,cz),l in ents.items(): er.setdefault((cx>>5,cz>>5),{})[(cx&31)+(cz&31)*32]=zlib.compress(root({'DataVersion':DV,'Position':np.array([cx,cz],'>i4'),'Entities':l}),6)
write(O+'/dimensions/minecraft/overworld/entities',er); print('entities',sum(map(len,ents.values())))
sx,sz=0,24; col=V[:,sz+128,sx+128]; sy=int(np.where(col[:230]>0)[0][-1])-63
ver={'Id':DV,'Name':'26.2','Series':'main','Snapshot':Byte(0)}
lev={'Data':{'DataVersion':DV,'version':19133,'Version':ver,'LevelName':O,'GameType':1,'allowCommands':Byte(1),'initialized':Byte(1),'Time':Long(6000),'LastPlayed':Long(int(time.time()*1000)),'WasModded':Byte(1),'ServerBrands':['fabric'],
 'difficulty_settings':{'difficulty':'peaceful','hardcore':Byte(0),'locked':Byte(0)},'spawn':{'dimension':'minecraft:overworld','pos':np.array([sx,sy,sz],'>i4'),'yaw':180.0,'pitch':0.0},'DataPacks':{'Enabled':['vanilla','fabric'],'Disabled':[]}}}
gzip.open(O+'/level.dat','wb').write(root(lev))
gen={'seed':Long(2026),'generate_structures':Byte(0),'bonus_chest':Byte(0),'dimensions':{
 'minecraft:overworld':{'type':'minecraft:overworld','generator':{'type':'minecraft:flat','settings':{'biome':'minecraft:the_void','features':Byte(0),'lakes':Byte(0),'layers':[{'block':'minecraft:air','height':1}],'structure_overrides':[]}}},
 'minecraft:the_nether':{'type':'minecraft:the_nether','generator':{'type':'minecraft:noise','settings':'minecraft:nether','biome_source':{'type':'minecraft:multi_noise','preset':'minecraft:nether'}}},
 'minecraft:the_end':{'type':'minecraft:the_end','generator':{'type':'minecraft:noise','settings':'minecraft:end','biome_source':{'type':'minecraft:the_end'}}}}}
gzip.open(O+'/data/minecraft/world_gen_settings.dat','wb').write(root({'DataVersion':DV,'data':gen}))
print('spawn',sx,sy,sz,'size',sum(os.path.getsize(os.path.join(a,f)) for a,_,fs in os.walk(O) for f in fs)/1e6,'MB')
