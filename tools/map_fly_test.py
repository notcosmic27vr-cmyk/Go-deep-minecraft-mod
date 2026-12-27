# is every room open to someone flying in from the hub? (needs a gap 1 wide and 2 high all the way)
src=open('walk.py').read(); exec(src[:src.index("s=(100+64")]); from scipy.ndimage import label
hard=sol.copy()
for i,p in enumerate(pal):
    n=p.split('[')[0][8:]
    if p.startswith('yeepmod:') and n in J and 'plant' not in J[n][4] and ',' in J[n][6]: hard|=(W==i)
f2=~hard[:-1]&~hard[1:]; L,_=label(f2); k=L[64+110,R+24,R]
for n,(x,y,z) in json.load(open('rooms.json')).items():
    b=(slice(max(1,int(y)+64-10),int(y)+64+16),slice(max(0,int(z)+R-12),int(z)+R+12),slice(max(0,int(x)+R-12),int(x)+R+12)); q=L[b]; print(f'{n:32}',[int(x),int(y),int(z)],'open',round(float((q==k).sum()/max(1,(q>0).sum())),2))
