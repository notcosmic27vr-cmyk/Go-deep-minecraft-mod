# Mushroom-cave stone for deepslate and tuff, and Go Deep backgrounds for ores. Runs in the pack folder.
import cv2,numpy as np,zipfile,re
exec(open('/home/claude/b/ground.py').read().split("# colours and contrast")[0])
B='assets/minecraft/optifine/ctm/'
st=[cv2.imread(B+f'stone/{i}.png').astype('f4') for i in range(9)]; m=np.mean([x.mean((0,1)) for x in st],0)
def put(name,tiles,w,match):
    d=B+name; os.makedirs(d,exist_ok=True)
    for i,t in enumerate(tiles): cv2.imwrite(f'{d}/{i}.png',t.clip(0,255).round().astype('u1'))
    open(f'{d}/{name}.properties','w').write(f'method=repeat\nmatchTiles={match}\ntiles=0-{len(tiles)-1}\nwidth={w}\nheight={w}\n')
    for n in match.split(): cv2.imwrite(T+n+'.png',tiles[0].clip(0,255).round().astype('u1'))
deep=[(x.mean(2,keepdims=True)/m.mean()-1)*1.15*np.array([92,54,66],'f4')+np.array([92,54,66],'f4') for x in st]      # hard: dark indigo rock
put('deepslate',deep,3,'deepslate deepslate_top')
tf=paint(9,np.array([118,82,98],'f4'),[(150,190,100,(3.4,2.4,2.8)),(160,90,20,(4,3,3.4))]); put('tuff',[tf[i//K*N:i//K*N+N,i%K*N:i%K*N+N] for i in range(K*K)],K,'tuff')      # weaker: mauve
# lush caves: painted moss, and rock with moss on it. mushroom caves: soft mauve ground on top of the weak stone
cut_=lambda im:[im[i//K*N:i//K*N+N,i%K*N:i%K*N+N] for i in range(K*K)]
moss=paint(21,np.array([60,100,68],'f4'),[(160,190,90,(1.8,2.6,2.2)),(300,60,16,(2.,3.,2.4))]); put('moss_block',cut_(moss),K,'moss_block moss_carpet')
big=np.vstack([np.hstack(x) for x in [[cv2.resize(st[(i%3)*3+j%3],(N,N),interpolation=cv2.INTER_AREA) for j in range(K)] for i in range(K)]]).astype('f4'); f1=cv2.GaussianBlur(np.tile(paint(22,np.array([0,0,0],'f4'),[(130,200,120,(1,1,1))]),(3,3,1)),(0,0),4)[S:2*S,S:2*S,:1]; f1=(f1-f1.mean())/f1.std(); mk_=np.clip(f1*1.4-.6,0,1)
put('mossy_cobblestone',cut_(big*np.array([.98,1.04,.98],'f4')*(1-mk_*.75)+moss*mk_*.75),K,'mossy_cobblestone')
myc=paint(23,np.array([134,84,122],'f4'),[(160,190,90,(3.,2.2,2.8)),(260,60,18,(4.,3.,3.8))]); put('mycelium_top',cut_(myc),K,'mycelium_top')
rng=np.random.default_rng(8); drop=np.zeros(S,int); x=0
while x<S: w=int(rng.integers(5,15)); drop[x:x+w]=rng.integers(9,24); x+=w
yy=np.arange(N)[:,None]; sd=tf.copy()
for r in range(K): p=slice(r*N,r*N+N); sd[p]=np.where((yy<drop[None])[...,None],myc[p],tf[p])
put('mycelium_side',cut_(sd),K,'mycelium_side')
put('sandstone',cut_(paint(24,np.array([82,126,150],'f4'),[(160,190,90,(3.,3.2,3.4)),(260,60,16,(4.,4.2,4.4))])),K,'sandstone sandstone_top sandstone_bottom')      # sand and clay deposits
put('clay',cut_(paint(25,np.array([108,134,154],'f4'),[(160,190,90,(3.,3.,3.2)),(200,70,20,(4.,4.,4.))])),K,'clay')
z=zipfile.ZipFile('/home/claude/mc262.jar'); rd=lambda n:cv2.imdecode(np.frombuffer(z.read(f'assets/minecraft/textures/block/{n}.png'),'u1'),cv2.IMREAD_COLOR); k=0
for f in z.namelist():
    q=re.fullmatch(r'assets/minecraft/textures/block/((deepslate_)?(coal|iron|copper|gold|redstone|emerald|lapis|diamond)_ore)\.png',f)
    if q:
        o=rd(q[1]).astype(int); hs=cv2.cvtColor(o.astype('u1'),cv2.COLOR_BGR2HSV); back=rd('deepslate' if q[2] else 'stone').astype(int); mask=((np.abs(o-back).max(2)>22)&((hs[...,1]>38)|(hs[...,2]<62 if 'coal' in q[1] else hs[...,2]>170))).astype('u1')
        bg=(deep if q[2] else st)[4].clip(0,255); n=bg.shape[0]; mk=cv2.resize(mask,(n,n),interpolation=cv2.INTER_NEAREST)[...,None]; up=cv2.resize(o.astype('u1'),(n,n),interpolation=cv2.INTER_NEAREST); cv2.imwrite(T+q[1]+'.png',np.where(mk,up,bg).astype('u1')); k+=1
print('ores',k)
im=[np.vstack([np.hstack(x[i*w:i*w+w]) for i in range(w)]) for x,w in ((st,3),(deep,3))]; im=[cv2.resize(x.clip(0,255).astype('u1'),(380,380)) for x in im]+[cv2.resize(tf[:384,:384].clip(0,255).astype('u1'),(380,380))]
o=np.hstack([cv2.resize(cv2.imread(T+n+'_ore.png'),(142,142)) for n in 'coal iron copper gold deepslate_coal deepslate_iron deepslate_diamond deepslate_redstone'.split()])[:,:1140]; cv2.imwrite('/tmp/d.png',np.vstack([np.hstack(im),np.hstack([o,np.zeros((142,1140-o.shape[1],3),'u1')])]))
