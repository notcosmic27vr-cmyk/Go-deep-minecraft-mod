# the news board's two screens, as a picture laid over the board (runs after allblocks.py and items.py; adds to res4)
import json,struct,numpy as np,os
from PIL import Image,ImageDraw,ImageFont
Z='/mnt/user-data/uploads/Go Deep/Minecraft mod/work/zip/'; F=lambda n,s:ImageFont.truetype(Z+n+'-Regular.ttf',s); A='res4/assets/yeepmod/'; K=670   # pixels per metre
im=Image.new('RGBA',(1024,1024),(0,0,0,0)); d=ImageDraw.Draw(im)
L=(0,0,502,711); R=(520,0,520+499,483); d.rectangle([L[0],L[1],L[2]+4,L[3]+4],fill=(17,19,22,255)); d.rectangle([R[0]-4,R[1],R[2]+4,R[3]+4],fill=(17,19,22,255))
def fit(n,t,w,s):
    while F(n,s).getlength(t)>w: s-=1
    return F(n,s)
y=150
for t in('Minecraft','Go Deep','Mod!'):
    f=fit('Jaro',t,430,112); d.text((251,y),t,font=f,fill=(255,255,255,255),anchor='mm'); y+=132
d.rectangle([150,500,352,504],fill=(241,196,35,255)); d.text((251,560),'Updated 12/26',font=F('Quantico',26),fill=(125,130,136,255),anchor='mm')
cx=(R[0]+R[2])/2; d.text((cx,48),'Earn braincells',font=F('Jaro',44),fill=(241,196,35,255),anchor='mm')
for i,(a,b) in enumerate((('Gather','Break plants and rocks'),('Build','Place Go Deep blocks'),('Research','Free ones every day'))):
    y=100+i*122; d.rounded_rectangle([R[0]+18,y,R[2]-18,y+108],10,fill=(38,43,49,255)); d.text((R[0]+38,y+34),a,font=F('Jaro',34),fill=(255,255,255,255),anchor='lm'); d.text((R[0]+38,y+76),b,font=F('Quantico',25),fill=(170,177,184,255),anchor='lm')
for x,t in((0,'NEWS'),(300,'JOBS')): d.text((x+134,760),t,font=F('Jaro',58),fill=(236,240,245,255),anchor='mm')
a=np.array(im); a[...,3]=np.where(a[...,3]>127,255,0); edge=a[...,3]==0; a[edge]=(200,205,212,0); Image.fromarray(a).save(A+'textures/block/news_board.png')
# metres on the board -> blocks from the first piece. The model is 4.25 wide, its front faces +z
lo=-1.0; mx=lambda x:x*2+2; my=lambda y:(y+1.0)*2
hi_z=1.0-0.0; zf=None
raw=open('res3/godeep_meshes.bin','rb').read(); p=4
for _ in range(struct.unpack('>i',raw[:4])[0]):
    n=struct.unpack('>H',raw[p:p+2])[0]; name=raw[p+2:p+2+n].decode(); p+=2+n; i,b=struct.unpack('>HH',raw[p:p+4]); p+=4+3*i; c=struct.unpack('>%di'%b,raw[p:p+4*b]); p+=4*b
    if name=='gd_challenges_board': q=np.frombuffer(raw[p:p+40*sum(c)],'>u2').reshape(-1,4,5)[...,:3].astype('>u2').view('>i2').astype(float)/1024
    p+=40*sum(c)
v=q.reshape(-1,3); mnx,mny,mxz=v[:,0].min(),v[:,1].min(),v[:,2].max()
X=lambda x:(x+1.0625)*2+mnx; Y=lambda y:(y+1.0)*2+mny; Zz=lambda z:mxz-(z+1.0)*2       # the mesh runs from -1.0625, -1 and (towards you) -1 metres
def quad(x0,x1,y0,y1,z,box):
    u=lambda x,y:(x/1024,y/1024); a,b,c,e=box; return [(X(x0),Y(y1),Zz(z),*u(a,b)),(X(x0),Y(y0),Zz(z),*u(a,e)),(X(x1),Y(y0),Zz(z),*u(c,e)),(X(x1),Y(y1),Zz(z),*u(c,b))]
Q=[quad(-.781,-.032,-.623,.4385,-.162,L),quad(.032,.777,-.283,.4385,-.162,R),quad(-.606,-.206,.48,.58,-.178,(0,727,268,794)),quad(.206,.606,.48,.58,-.178,(300,727,568,794))]
rec=b''.join(struct.pack('>hhhHH',*(round(k*1024) for k in v[:3]),*(round(min(1,max(0,k))*65535) for k in v[3:])) for f in Q for v in f)
f='res4/godeep_item_meshes.bin'; b=open(f,'rb').read(); n=struct.unpack('>i',b[:4])[0]; e=b'gd_news_text'
if e not in b: open(f,'wb').write(struct.pack('>i',n+1)+b[4:]+struct.pack('>H',len(e))+e+struct.pack('>HH',1,1)+struct.pack('>bbb',0,0,0)+struct.pack('>i',len(Q))+rec)
T={'palette':'yeepmod:block/news_board','particle':'yeepmod:block/news_board'}; json.dump({'fabric:type':'yeepmod:part','mesh':'gd_news_text','part':0,'textures':T},open(A+'models/block/gd_news_text.json','w'))
bs=json.load(open('res3/assets/yeepmod/blockstates/gd_challenges_board.json')); mp=[{'when':dict(k.split('=') for k in w.split(',')),'apply':m} for w,m in bs['variants'].items()]
for fc,r in(('south',0),('west',90),('north',180),('east',270)): mp.append({'when':{'facing':fc,'part':'0'},'apply':{'model':'yeepmod:block/gd_news_text',**({'y':r} if r else {})}})
json.dump({'multipart':mp},open(A+'blockstates/gd_challenges_board.json','w')); print('news quads',len(Q),'z',Zz(-.162),X(-.781),Y(-.623))
# window pictures
os.makedirs(A+'textures/gui',exist_ok=True)
for a,b,s in(('researchMain-currency-icon','braincell',64),('researchTree-complete-icon','complete',32)): Image.open(Z+a+'.png').convert('RGBA').resize((s,s),Image.LANCZOS).save(A+f'textures/gui/{b}.png')
g=Image.open(Z+'researchTree_background.png').convert('RGB'); print('board texture',g.getextrema()); k=np.array(g).astype('f4'); k=(k/k.mean()*235).clip(0,255); Image.fromarray(k.astype('u1')).convert('RGBA').save(A+'textures/gui/research_background.png')
