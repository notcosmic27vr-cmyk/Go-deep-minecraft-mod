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
z=zipfile.ZipFile('/home/claude/mc262.jar'); rd=lambda n:cv2.imdecode(np.frombuffer(z.read(f'assets/minecraft/textures/block/{n}.png'),'u1'),cv2.IMREAD_COLOR); k=0
for f in z.namelist():
    q=re.fullmatch(r'assets/minecraft/textures/block/((deepslate_)?(coal|iron|copper|gold|redstone|emerald|lapis|diamond)_ore)\.png',f)
    if q:
        o=rd(q[1]).astype(int); hs=cv2.cvtColor(o.astype('u1'),cv2.COLOR_BGR2HSV); back=rd('deepslate' if q[2] else 'stone').astype(int); mask=((np.abs(o-back).max(2)>22)&((hs[...,1]>38)|(hs[...,2]<62 if 'coal' in q[1] else hs[...,2]>170))).astype('u1')
        bg=(deep if q[2] else st)[4].clip(0,255); n=bg.shape[0]; mk=cv2.resize(mask,(n,n),interpolation=cv2.INTER_NEAREST)[...,None]; up=cv2.resize(o.astype('u1'),(n,n),interpolation=cv2.INTER_NEAREST); cv2.imwrite(T+q[1]+'.png',np.where(mk,up,bg).astype('u1')); k+=1
print('ores',k)
im=[np.vstack([np.hstack(x[i*w:i*w+w]) for i in range(w)]) for x,w in ((st,3),(deep,3))]; im=[cv2.resize(x.clip(0,255).astype('u1'),(380,380)) for x in im]+[cv2.resize(tf[:384,:384].clip(0,255).astype('u1'),(380,380))]
o=np.hstack([cv2.resize(cv2.imread(T+n+'_ore.png'),(142,142)) for n in 'coal iron copper gold deepslate_coal deepslate_iron deepslate_diamond deepslate_redstone'.split()])[:,:1140]; cv2.imwrite('/tmp/d.png',np.vstack([np.hstack(im),np.hstack([o,np.zeros((142,1140-o.shape[1],3),'u1')])]))
