# Planks, cobblestone, smooth stone and bricks straight from the game's texture sheet at the game's scale: one sheet tile covers 4 blocks.
import cv2,numpy as np,os,glob
tp='/home/claude/tp/assets/minecraft/'; at=cv2.imread('/home/claude/w/Atlas_Opaque.png')[...,0].reshape(-1,256,256).astype('f4')
for n,(k,c) in {'oak_planks':(16,(131,108,96)),'cobblestone':(17,(63,70,83)),'smooth_stone':(20,(71,79,94)),'bricks':(18,(129,73,73))}.items():
    d=tp+f'optifine/ctm/{n}'; os.makedirs(d,exist_ok=True); [os.remove(f) for f in glob.glob(d+'/*')]
    g=np.tile(at[k]/at[k].mean(),(3,3)); g=cv2.resize(g,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)[512:1024,512:1024]; im=(g[...,None]*np.array(c[::-1],'f4')).clip(0,255).round().astype('u1')
    for i in range(16): cv2.imwrite(f'{d}/{i}.png',im[i//4*128:i//4*128+128,i%4*128:i%4*128+128])
    open(f'{d}/{n}.properties','w').write(f'method=repeat\nmatchTiles={n}\ntiles=0-15\nwidth=4\nheight=4\n'); y,x=(3,2) if n=='cobblestone' else (0,0); cv2.imwrite(tp+f'textures/block/{n}.png',im[y*128:y*128+128,x*128:x*128+128])
