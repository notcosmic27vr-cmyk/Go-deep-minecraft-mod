import zipfile,subprocess,re,sys,glob,os
# every game method/field the mod's compiled classes mention must exist in 26.3 (or a parent class)
import struct
def parse(b):
    n=struct.unpack('>H',b[8:10])[0]; i=10; cp=[None]*n; k=1
    while k<n:
        t=b[i]
        if t==1: l=struct.unpack('>H',b[i+1:i+3])[0]; cp[k]=b[i+3:i+3+l].decode('utf8','replace'); i+=3+l
        elif t in(7,8,16,19,20): cp[k]=(t,struct.unpack('>H',b[i+1:i+3])[0]); i+=3
        elif t in(3,4): i+=5
        elif t in(5,6): i+=9; k+=1
        elif t==15: i+=4
        else: cp[k]=(t,*struct.unpack('>HH',b[i+1:i+5])); i+=5
        k+=1
    cl=lambda x: cp[cp[x][1]] if x else None
    acc,this,sup,ni=struct.unpack('>HHHH',b[i:i+8]); i+=8; its=[cl(struct.unpack('>H',b[i+2*q:i+2*q+2])[0]) for q in range(ni)]; i+=2*ni; mem={}
    for kind in range(2):
        c=struct.unpack('>H',b[i:i+2])[0]; i+=2
        for _ in range(c):
            a,nm,ds,na=struct.unpack('>HHHH',b[i:i+8]); i+=8; mem[(cp[nm],cp[ds])]=a
            for _ in range(na): l=struct.unpack('>I',b[i+2:i+6])[0]; i+=6+l
    refs=[(cl(e[1]),cp[cp[e[2]][1]],cp[cp[e[2]][2]]) for e in cp if isinstance(e,tuple) and e[0] in(9,10,11)]
    return cl(this),cl(sup),its,mem,refs,[cp[e[1]] for e in cp if isinstance(e,tuple) and e[0]==7]
jar=sys.argv[1]; zs=[zipfile.ZipFile(p) for p in [jar,'/home/claude/mc263.jar',*glob.glob('/home/claude/lib263/*.jar'),*glob.glob('/home/claude/fapi/*.jar')]]; idx={}
for z in reversed(zs):
    for n in z.namelist():
        if n.endswith('.class'): idx[n[:-6]]=z
memo={}
def C(n):
    if n not in memo: memo[n]=parse(idx[n].read(n+'.class')) if n in idx else None
    return memo[n]
OBJ={'getClass','hashCode','equals','toString','clone','notify','notifyAll','wait','name','ordinal','compareTo','getMessage','describeConstable','getDeclaringClass','<init>'}
def find(c,m,top=True):
    if c.startswith(('java','[','jdk','sun')): return top or m[0] in OBJ or c not in('java/lang/Object','java/lang/Enum','java/lang/Record')
    k=C(c)
    if k is None: return False
    if m in k[3]: return True
    return any(find(p,m,False) for p in [k[1],*k[2]] if p)
bad=set(); cnt=0
for n in zs[0].namelist():
    if n.endswith('.class'):
        k=C(n[:-6])
        for o,a,d in k[4]:
            cnt+=1
            if not o.startswith(('java','[')) and not find(o,(a,d)): bad.add((n[:-6].split('/')[-1],o,a,d))
        for o in k[5]:
            if not o.startswith(('[','java','sun')) and o not in idx: bad.add((n[:-6],'CLASS '+o))
        # abstract methods of the parents all implemented?
print('refs',cnt,'broken',len(bad)); [print(x) for x in sorted(bad)]
