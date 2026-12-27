# compares every placed object with where the game has it
import pickle,numpy as np,collections
exec(open('view.py').read().split("CUB={")[0])
R_=pickle.load(open('res.pkl','rb')); F={'south':0,'west':90,'north':180,'east':270}; out=collections.defaultdict(list)
for name,n,fn,up,T,cells,off in R_:
    P=[]
    for i,c in enumerate(cells):
        st={'facing':fn,'part':str(i)}
        for u in ('upright','open'):
            pass
        import json
        if name not in BS: BS[name]=json.load(open(A+f'blockstates/{name}.json')).get('variants',{})
        k0=next(iter(BS[name])); 
        if 'upright' in k0: st['upright']=str(up).lower()
        if 'open' in k0: st['open']='false'
        r=model(f'yeepmod:{name}['+','.join(f'{k}={v}' for k,v in st.items())+']')
        if r is None or not len(r[0]): continue
        x,z=c[0],c[2]; x,z={'south':(x,z),'west':(-z,x),'north':(-x,-z),'east':(z,-x)}[fn]; P.append(r[0].reshape(-1,3)+[x+off[0],c[1]+off[1],z+off[2]])
    if not P: continue
    P=np.concatenate(P); d=np.r_[P.min(0)-T.min(0),P.max(0)-T.max(0)]; out[name].append((np.abs((d[:3]+d[3:])/2).max(),((d[:3]+d[3:])/2).round(2).tolist(),n))
rows=sorted(((np.median([x[0] for x in v]),k,len(v),v[0][1]) for k,v in out.items()),reverse=True)
print('objects',len(R_)); [print(*r) for r in rows[:45]]
