# The older models: big triangles that cross several blocks are cut at every block edge, and each block draws its own share, so shadows are right
import json,os,re,collections,numpy as np
def run(J):
    A=J+'/assets/yeepmod/'; OC=json.load(open('oldcells.json')); fams={}
    def res(m):
        while 1:
            p=A+'models/'+m.split(':')[1]+'.json'
            if not os.path.exists(p): return None
            j=json.load(open(p))
            if 'triangles' in j: return p if j.get('fabric:type')=='yeepmod:mesh' else None
            if not j.get('parent','').startswith('yeepmod'): return None
            m=j['parent']
    for b,L in OC.items():
        f=A+f'blockstates/{b}.json'
        if not os.path.exists(f): continue
        vs=json.load(open(f)).get('variants')
        if not vs: continue
        V=[(dict(x.split('=') for x in k.split(',') if x),v if isinstance(v,dict) else v[0]) for k,v in vs.items()]; G=collections.defaultdict(list)
        for s,c in L:
            d=dict(x.split('=') for x in s.split(',') if x); v=next((v for k,v in V if all(d.get(a)==z for a,z in k.items())),None)
            if v is None or v.get('x') or v.get('y'): continue
            p=res(v['model'])
            if p: G[tuple(sorted((a,z) for a,z in d.items() if a!='part'))].append((tuple(c),p))
        for g in G.values():
            if len(g)>1 and len({p for _,p in g})==len(g): fams.setdefault(tuple(sorted(g)),b)
    used=collections.Counter(p for g in fams for _,p in g); n0=n1=files=0; skip=[]; lost=0
    for g,b in fams.items():
        if any(used[p]>1 for _,p in g): skip.append(b); continue
        cells=np.array([c for c,_ in g]); out=[[] for _ in g]; a0=a1=0
        for gi,(c,p) in enumerate(g):
            for t in json.load(open(p))['triangles']:
                n0+=1; ex=t[15:]; q=np.array(t[:15],float).reshape(3,5); q[:,:3]+=c; nr=np.cross(q[1,:3]-q[0,:3],q[2,:3]-q[0,:3]); L=np.linalg.norm(nr); a0+=L/2
                if L<1e-9: continue
                P=[q]
                for ax in range(3):
                    N=[]
                    for s in P:
                        lo,hi=int(np.floor(s[:,ax].min()+1e-4)),int(np.ceil(s[:,ax].max()-1e-4))
                        if hi-lo<=1: N.append(s); continue
                        for k in range(lo,hi):
                            z=s
                            for sg,e in ((1,k),(-1,k+1)):
                                d=(z[:,ax]-e)*sg; r=[]
                                for j in range(len(z)):
                                    u,w=d[j-1],d[j]
                                    if (u>1e-7 and w<-1e-7) or (u<-1e-7 and w>1e-7): r.append(z[j-1]+(z[j]-z[j-1])*(u/(u-w)))
                                    if w>=-1e-7: r.append(z[j])
                                z=np.array(r)
                                if len(z)<3: break
                            if len(z)>=3: N.append(z)
                    P=N
                for s in P:
                    m=s[:,:3].mean(0)-nr/L*1e-3; k=np.floor(m); hit=np.where((cells==k).all(1))[0]; o=int(hit[0]) if len(hit) else int(np.abs(cells+.5-m).sum(1).argmin())
                    for i in range(1,len(s)-1):
                        z=s[[0,i,i+1]].copy(); ar=np.linalg.norm(np.cross(z[1,:3]-z[0,:3],z[2,:3]-z[0,:3]))/2
                        if ar<1e-8: continue
                        a1+=ar; z[:,:3]-=cells[o]; out[o].append([round(float(x),5) for x in z.reshape(-1)]+ex); n1+=1
        assert abs(a0-a1)<1e-3*max(1,a0),(b,a0,a1)
        for (c,p),t in zip(g,out):
            j=json.load(open(p)); j['triangles']=t or [[0,0,0,.5,.5]*3]; json.dump(j,open(p,'w'),separators=(',',':')); files+=1
    print('older shapes cut',len(fams)-len(skip),'files',files,'triangles',n0,'->',n1,'shared, left alone',skip[:12],len(skip))
