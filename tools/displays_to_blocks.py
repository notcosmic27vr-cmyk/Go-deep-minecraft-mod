# Turns the Nexus map's 1,292 display pieces into real painted blocks, cell by cell
import re,json,glob,zipfile,collections,itertools,numpy as np,cv2,sys
Z=zipfile.ZipFile('/mnt/user-data/outputs/yeepmod-1.21.0.jar'); A='assets/yeepmod/'
UP=[np.array(m).reshape(3,3) for m in ([1,0,0,0,1,0,0,0,1],[1,0,0,0,-1,0,0,0,-1],[1,0,0,0,0,1,0,-1,0],[1,0,0,0,0,-1,0,1,0],[0,-1,0,1,0,0,0,0,1],[0,1,0,-1,0,0,0,0,1])]
RO=[np.array(m).reshape(3,3) for m in ([1,0,0,0,1,0,0,0,1],[0,0,-1,0,1,0,1,0,0],[-1,0,0,0,1,0,0,0,-1],[0,0,1,0,1,0,-1,0,0])]
T={tuple((UP[t//4]@RO[t%4]).reshape(-1)):t for t in range(24)}
CELLS=json.load(open('cells.json')) if len(sys.argv)<2 else {}      # block -> [cells, light, sound, has upright, has open]
S=[]
for l in open('d/data/nx/function/disp.mcfunction'):
    m=re.match(r'summon item_display (\S+) (\S+) (\S+) ',l)
    if m: S.append((np.array([float(x) for x in m.groups()]),re.search(r'item_model":"([^"]+)"',l)[1],np.array([float(x.strip().rstrip('f')) for x in re.search(r'transformation:\[([^\]]*)\]',l)[1].split(',')]).reshape(4,4)))
rd=lambda p:cv2.imdecode(np.frombuffer(Z.read(p),'u1'),-1)[...,2::-1]
hx=lambda c:'%02x%02x%02x'%tuple(int(x) for x in c)
def model(m):
    """-> block id, paint, glow"""
    ns,p=m.split(':')
    if ns=='yeepmod': return p,'',False
    d=json.load(open(f'r/assets/nexus/models/item/{p}.json')); t=d['textures']['palette'].split(':block/')[1]; glow='emissive' in t; im=cv2.imread(f'r/assets/nexus/textures/block/{t}.png',-1)[...,2::-1]
    if 'mesh' not in d: b='white_wooden_'+re.sub(r'_item$','',d['parent'].split('shape/')[1])
    else: b=d['mesh']
    if t.startswith('c_'): return b,'*='+t[2:8],glow or t.endswith('b') and len(t)>8
    if t.startswith('t_'):
        o=json.loads(Z.read(A+f'models/block/{b}_item.json'))['textures']['palette'].split('block/')[1]; src=rd(A+f'textures/block/{o}.png').reshape(-1,3).astype(float); k=(im.reshape(-1,3).astype(float).mean(0)/src.mean(0)); return b,'*='+hx((k*src.mean(0)).clip(0,255)),glow
    o=json.loads(Z.read(A+f'models/block/{b}_item.json'))['textures']['palette'].split('block/')[1]; a=rd(A+f'textures/block/{o}.png').reshape(-1,3); n=im.reshape(-1,3); fr=t[2:8]
    q=np.abs(a.astype(int)-np.array([int(fr[i:i+2],16) for i in(0,2,4)])).max(1)<3; c=collections.Counter(z for z in map(tuple,n[q].tolist()) if z!=(0,0,0)); return b,f'{fr}={hx(c.most_common(1)[0][0])}' if c else '',glow
if __name__=='__main__' and len(sys.argv)>1:
    print(collections.Counter(model(m)[0] for _,m,_ in S).most_common(200)); 
if __name__=='__main__' and len(sys.argv)<2:
    # everything the map builds out of ordinary blocks
    W={}; F=sorted(glob.glob('d/data/nx/function/b[0-9]*.mcfunction'),key=lambda f:int(re.search(r'b(\d+)',f)[1]))
    for f in F:
        for l in open(f):
            m=re.match(r'setblock (-?\d+) (-?\d+) (-?\d+) (\S+)',l)
            if m: W[tuple(map(int,m.groups()[:3]))]=m[4]
            m=re.match(r'fill (-?\d+) (-?\d+) (-?\d+) (-?\d+) (-?\d+) (-?\d+) (\S+)(.*)',l)
            if m and 'replace' not in m[8]:
                g=list(map(int,m.groups()[:6]))
                for q in itertools.product(*[range(min(g[i],g[i+3]),max(g[i],g[i+3])+1) for i in range(3)]):
                    if m[7].endswith('air'): W.pop(q,None)
                    else: W[q]=m[7]
    C=collections.defaultdict(list); bad=[]; off=0; turned=0
    for E,m,M in S:
        b,paint,glow=model(m)
        if b not in CELLS: bad.append(b); continue
        R=M[:3,:3].round().astype(int); t=T[tuple(R.reshape(-1))]; turned+=t>3; a=E+M[:3,3]; B=np.floor(a+1e-6).astype(int); o=(a-B-.5).round(4)
        # a nudge of exactly half a block goes with whichever side has more room
        cells,light,snd=CELLS[b]; best=None
        for sh in itertools.product(*[((0,) if abs(v)<.49 else (0,-1 if v<0 else 1)) for v in o]):
            n=sum(tuple(int(v) for v in B+sh+R@np.array(c)) in W for c in cells)
            if best is None or n<best[0]: best=(n,sh)
        B=B+best[1]; o=o-np.array(best[1]); off+=np.abs(o).max()>.001
        for i,c in enumerate(cells):
            q=R@np.array(c); C[tuple(int(v) for v in B+q)].append((b,i,t,q,o,paint,glow,light,snd))
    clash=[p for p in C if p in W]; two=[p for p,v in C.items() if len(v)>1]
    print('displays',len(S),'cells',len(C),'unknown',collections.Counter(bad),'off grid',off,'tipped',turned,'cells already holding a block',len(clash),collections.Counter(re.sub(r'\[.*','',W[p]) for p in clash).most_common(12),'shared cells',len(two))
    rest=[(p,v) for p,v in W.items() if v.startswith(('barrier','light')) and p not in C]; print('invisible blocks left alone',collections.Counter(re.sub(r'\[.*','',v) for _,v in rest),rest[:6]); gone=[p for p,v in rest if v=='barrier' and any((p[0]+a,p[1]+b_,p[2]+c) in C for a in(-1,0,1) for b_ in(-1,0,1) for c in(-1,0,1))]; print('barriers next to a converted piece',len(gone))
    def piece(b,i,t,q,o,paint,glow,light,snd):
        s=f'{{state:"yeepmod:{b}[facing=south,part={i}]"'
        if t: s+=f',turn:{t}'
        for k,v in zip('xyz',q):
            if v: s+=f',{k}:{int(v)}'
        for k,v in zip(('dx','dy','dz'),o):
            if abs(v)>.001: s+=f',{k}:{v:g}f'
        if paint: s+=f',paint:"{paint}"'
        return s+(',glow:1b' if glow else '')+'}'
    out=[]; ow=0
    for p in sorted(C,key=lambda p:(p[1],p)):
        L=list(C[p])
        if p in W:           # keep the ordinary block that was there too
            m=re.match(r'yeepmod:(\w+?)(?:\[(.*)\])?$',W[p])
            if m and m[1] in CELLS:
                d=dict(x.split('=') for x in (m[2] or '').split(',') if x); i=int(d.get('part',0)); f={'south':0,'west':1,'north':2,'east':3}[d.get('facing','south')]
                if d.get('upright')!='true': cells,light,snd=CELLS[m[1]]; L.insert(0,(m[1],i,f,RO[f]@np.array(cells[i]),np.zeros(3),'',False,light,snd)); ow+=1
                else: L=L
        lt=max([12 if v[6] else v[7] for v in L]+[int(x) for x in re.findall(r'^light\[level=(\d+)',W.get(p,''))]); out.append(f'setblock {p[0]} {p[1]} {p[2]} yeepmod:painted[light={lt},sound={L[0][8]}]{{pieces:[{",".join(piece(*v) for v in L)}]}} strict')
    print('commands',len(out),'kept ordinary blocks',ow,'longest',max(map(len,out)),'glowing',sum(',glow' in x for x in out))
    ys=[p[1] for p in [*W,*C]]; print('heights',min(ys),max(ys))
    import os,shutil; shutil.rmtree('new',ignore_errors=True); shutil.copytree('d','new'); fd='new/data/nx/function/'; os.remove(fd+'disp.mcfunction')
    n=2500; parts=[out[i:i+n] for i in range(0,len(out),n)]
    for i,x in enumerate(parts):
        open(fd+f'p{i}.mcfunction','w').write('\n'.join(x)+f'\ntitle @a actionbar "Placing painted blocks {i+1}/{len(parts)}"\nschedule function nx:{"p%d"%(i+1) if i+1<len(parts) else "done"} 5t\n')
    br=[]
    for f in F:
        for l in open(f):
            m=re.match(r'fill (\S+ \S+ \S+ \S+ \S+ \S+) barrier',l)
            if m: br.append(f'fill {m[1]} air replace barrier strict')
            m=re.match(r'setblock (\S+ \S+ \S+) barrier',l)
            if m: br.append(f'fill {m[1]} {m[1]} air replace barrier strict')
    pre=['kill @e[tag=nx]']+br; print('barrier commands',len(br))
    open(fd+'disp.mcfunction','w').write('\n'.join(pre)+'\nfunction nx:p0\n'); open(fd+'done.mcfunction','w').write('title @a actionbar "Nexus built"\nsay Nexus built: every piece is a real block now\nschedule function nx:unforce 60s\n')
    # for a world that is already built: only swap the displays
    open(fd+'swap.mcfunction','w').write('forceload add -64 -64 63 63\nschedule function nx:disp 5s\n')
    json.dump({str(k):[ (v[0],v[1],v[2],v[5]) for v in x] for k,x in C.items()},open('conv.json','w'))
