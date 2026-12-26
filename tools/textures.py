# Go Deep grass, soil and rock for the CTM pack: atlas slice x tint, one 256px slice over 3x3 blocks (Go Deep's triplanar scale)
import numpy as np,cv2,os,glob,json,shutil
B='assets/minecraft/'; T=B+'textures/block/'; C=B+'optifine/ctm/'; N=160
at=cv2.imread('/home/claude/w/Atlas_Opaque.png')[...,:3].reshape(-1,256,256,3).astype('f4')
def sheet(s,rgb):
    a=np.tile(at[s],(3,3,1)); a=cv2.resize(a,(N*9,N*9),interpolation=cv2.INTER_CUBIC)[N*3:N*6,N*3:N*6]
    return np.clip(a/255*np.array(rgb[::-1],'f4'),0,255)
def ctm(name,img,h=3):
    d=C+name; os.makedirs(d,exist_ok=True); [os.remove(f) for f in glob.glob(d+'/*')]
    for i in range(9): cv2.imwrite(f'{d}/{i}.png',img[i//3*N:i//3*N+N,i%3*N:i%3*N+N].round().astype('u1'))
    open(f'{d}/{name}.properties','w').write(f'method=repeat\nmatchTiles={name}\ntiles=0-8\nwidth=3\nheight=3\n')
    cv2.imwrite(T+name+'.png',cv2.resize(img[:N,:N],(256,256),interpolation=cv2.INTER_CUBIC).clip(0,255).round().astype('u1'))
# ground as on the menu worlds (MainMenuWorlds_Block): slice 3 is clay and slice 10 is farm soil, so not those
grass=sheet(15,(53,85,59)); soil=sheet(20,(112,99,83)); rock=sheet(9,(75,83,99))
# the old smooth stone texture belongs on smooth stone; brighten it and cobblestone to Go Deep's real stone tint (4b5263)
smooth=sheet(20,(75,83,99)); cob=sheet(17,(75,83,99))
ctm('stone',rock); ctm('smooth_stone',smooth); ctm('cobblestone',cob); ctm('dirt',soil); ctm('grass_block_top',grass)
rng=np.random.default_rng(7); drop=np.zeros(N*3); x=0      # chunky, tiling grass fringe
while x<N*3:
    w=int(rng.integers(12,34)); w=N*3-x if N*3-x-w<12 else w; drop[x:x+w]=rng.integers(30,74); x+=w
yy=np.arange(N)[:,None]; side=soil.copy()
for r in range(3):
    p=slice(r*N,r*N+N); m=(yy<drop[None])[...,None]; edge=((yy>=drop[None]-7)&(yy<drop[None]))[...,None]; sh=((yy>=drop[None])&(yy<drop[None]+7))[...,None]
    side[p]=np.where(m,np.where(edge,grass[p]*.82,grass[p]),np.where(sh,soil[p]*.72,soil[p]))
ctm('grass_block_side',side)
os.makedirs(B+'models/block',exist_ok=True); os.makedirs(B+'textures/colormap',exist_ok=True)
json.dump({"parent":"minecraft:block/cube_bottom_top","textures":{"particle":"minecraft:block/dirt","bottom":"minecraft:block/dirt","top":"minecraft:block/grass_block_top","side":"minecraft:block/grass_block_side"}},open(B+'models/block/grass_block.json','w'),indent=1)
cv2.imwrite(B+'textures/colormap/grass.png',np.full((256,256,3),(105,160,90),'u1'))   # short grass and ferns match the ground
os.makedirs(B+'blockstates',exist_ok=True)             # no random rotation, or the pattern breaks between blocks
for n in ('dirt','stone'): json.dump({"variants":{"":{"model":f"minecraft:block/{n}"}}},open(B+f'blockstates/{n}.json','w'))
json.dump({"variants":{"snowy=false":{"model":"minecraft:block/grass_block"},"snowy=true":{"model":"minecraft:block/grass_block_snow"}}},open(B+'blockstates/grass_block.json','w'))
m=json.load(open('pack.mcmeta')); m['pack']['description']='Go Deep textures: grass, dirt, rock, smooth stone, cobblestone, planks, bricks, logs, connected glass'; json.dump(m,open('pack.mcmeta','w'),indent=2)
# preview: a little hill, tiles picked by world position
def tile(n,a,b): return cv2.imread(f'{C}{n}/{(b%3)*3+a%3}.png')
top=np.vstack([np.hstack([tile('grass_block_top',x,z) for x in range(6)]) for z in range(2)])
rows=[['grass_block_side']*6,['dirt']*6,['stone']*6,['stone']*6,['cobblestone']*3+['smooth_stone']*3]
f=np.vstack([np.hstack([tile(n,x,y) for x,n in enumerate(r)]) for y,r in enumerate(rows)]); P=np.vstack([(top*1.1).clip(0,255),(f*.92)]).astype('u1'); cv2.imwrite('/home/claude/b/tex.png',P)
