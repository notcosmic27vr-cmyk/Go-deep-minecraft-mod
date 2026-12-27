# Older textures brought to the game's own average colours. Safe to run again: gains are worked out from what is there.
import cv2,numpy as np,glob,os
tp='/home/claude/tp/assets/minecraft/'
def gain(fs,t):
    m=np.mean([cv2.imread(f)[...,:3].mean((0,1)) for f in fs],0); g=np.array(t[::-1])/m
    for f in fs: i=cv2.imread(f,-1).astype('f4'); i[...,:3]*=g; cv2.imwrite(f,i.clip(0,255).round().astype('u1'))
    return g[::-1].round(2)
for n,t in {'oak_planks':(131,108,96),'cobblestone':(63,70,83),'smooth_stone':(71,79,94),'oak_log':(61,53,47),'oak_log_top':(191,172,153)}.items():
    print(n,gain(glob.glob(tp+f'optifine/ctm/{n}/*.png') or [tp+f'textures/block/{n}.png'],t),gain([tp+f'textures/block/{n}.png'],t))
