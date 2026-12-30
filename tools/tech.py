# research trees, crafting / furnace / mixing recipes from the game's files -> tech.json
import json,pickle,re
exec(open('names.py').read().split('d_={}')[0]) if False else None
W='/mnt/user-data/uploads/Go Deep/Minecraft mod/work/'
T,S=pickle.load(open(W+'trees.pkl','rb')); GD=pickle.load(open('/home/claude/it/gd.pkl','rb')); IT={x['key']:x['id'] for x in json.load(open('items.json'))}
r3,tag=json.load(open('reg3.json')); B={v[1].split('/')[-1]:k for k,v in tag.items() if k.startswith('gd_') or 'crate' in k}
conv=open('conv.py').read(); B.update({p.split('/')[-1]:n for n,p in re.findall(r"'(\w+)':\('([\w./]+)','",conv)})
B.update({'chest_wood_1x1':'wooden_chest','chest_wood_1x2':'large_wooden_chest','chest_bronze_1x2x2':'copper_chest','smartStorage_1x6x3':'smart_storage','smartStorageInput_1x1x2':'smart_storage_input','smartStorageDispenser_1x1x2':'smart_storage_output',
 'craftingTable_tier1':'stone_crafting_table','furnace_tier1':'sandstone_furnace','furnace_tier2':'dark_furnace','researchTree_main':'research_tree','achievementsBoard':'achievements_board','warpBeacon_1x1x2':'warp_beacon','dirt_1x1':'yeep_soil','crop_wheat_seeds':'wheat_seeds','glass_2x2':'glass'})
PILES={'wood_plankPiles':'plankpile_','wood_palettePiles':'palettepile_'}
names=json.load(open('jar/assets/yeepmod/lang/en_us.json')); ok=lambda i:'item.yeepmod.'+i in names
def rid(k,isb): i=(B if isb else IT).get(k); return i if i and ok(i) else None
rec=[]; miss=[]
for r in GD['CraftingManager']['craftingRecipeDatasRaw']:
    R=[[(rid(c['key'],c['isBlock']) or '?'+c['key']) if c['key'] else '' for c in q['items']] for q in r['rows']]; o=rid(r['result']['key'],r['result']['isBlock'])
    w=max(map(len,R)); R=[q+['']*(w-len(q)) for q in R]
    while R and not any(R[0]): R.pop(0)
    while R and not any(R[-1]): R.pop()
    while not any(q[0] for q in R): R=[q[1:] for q in R]
    while not any(q[-1] for q in R): R=[q[:-1] for q in R]
    if o is None or any(c.startswith('?') for q in R for c in q): miss.append((r['result']['key'],o,[c for q in R for c in q if c[:1]=='?'][:2])); continue
    rec.append((o,1+r['resultBonusItemCount'],R,r['result']['key']))
print(len(rec),'recipes; left out',miss)
sets={s['blockSetKey']:s for s in GD['BlockManager']['blockSetDatasRaw']}
def members(k):          # which blocks a set unlocks, by the game's naming
    s=sets[k]
    if s['manualBlockKeys']: return [m['key'] for m in s['manualBlockKeys']]
    m=re.fullmatch(r'(\w+?)Blocks_(basic|slabs|slopes)',k)
    if m: a=m[1]; pat={'basic':rf'{a}_\d+x\d+(x[124])?','slabs':rf'{a}_\d+x\d+(x\d)?x0\.\d+','slopes':rf'{a}_slope.*'}[m[2]]
    elif k=='logBlocks': pat=r'log_.*'
    elif k=='glassBlocks': pat=r'glass_.*'
    elif k.endswith('Decorations'): a=k[:-11]; pat=rf'{a}_(?!\d|slope).*'
    else: pat=re.escape(re.sub(r'_\d.*','',s['representativeBlockKey']).split('_open')[0].replace('_closed',''))+'.*'
    return [b for b in B if re.fullmatch(pat,b)]
title={x['key']:x['displayName'] for x in GD['ItemManager']['itemDatasRaw']}; title.update({b['blockKey']:b['displayName'] for b in GD['BlockManager']['blockDefinitionsRaw']})
nodes=[]; ends=[]
for t in('main','colony'):
    N=T[t][0]; ix={}
    for i,v in N.items():
        if v['cos']: key='c:'+v['cos']; un=[]; ti={'burlapSack':'Burlap Sack Outfit','miner':'Miner Outfit'}[v['cos']]; ic='gd_item_resource_cloth' if 'burlap' in v['cos'] else 'gd_item_player_head'
        elif v['set']: key='s:'+v['set']; un=[k[13:] for k in names if k.startswith('item.yeepmod.'+PILES[v['set']])] if v['set'] in PILES else [B[m] for m in members(v['set']) if m in B and ok(B[m])]; ti=sets[v['set']]['displayName']; ic=un[0] if v['set'] in PILES else B.get(sets[v['set']]['representativeBlockKey'])
        elif v['item']: key='i:'+v['item']; ic=rid(v['item'],0); un=[ic]; ti=title.get(v['item'],v['item'])
        else: key='b:'+v['block']; ic=rid(v['block'],1); un=[ic]; ti=title.get(v['block'],v['block'])
        if not ic or not ok(ic): print('no icon',t,v,ic); ic=un[0] if un and un[0] else 'gd_item_resource_wood'
        ix[i]=len(nodes); nodes.append(dict(tree=t,key=key,title=ti,icon=ic,x=round(v['x'],4),y=round(v['y'],4),price=v['price'],free=v['free']=='1' or v['item'] in('pickaxe_wooden','handheldRadio'),un=sorted({u for u in un if u}),con=v['con']))
    for i in N: nodes[ix[i]]['con']=sorted({ix[c] for c in nodes[ix[i]]['con'] if c in ix})
for i,n in enumerate(nodes):                 # links go both ways
    for c in n['con']:
        if i not in nodes[c]['con']: nodes[c]['con'].append(i)
seen=set(); todo=[i for i,n in enumerate(nodes) if n['free']]
while todo: i=todo.pop(); seen.add(i) if i not in seen else None; todo+=[c for c in nodes[i]['con'] if c not in seen]
print(len(nodes),'nodes, reachable',len(seen),'empty',[n['key'] for n in nodes if not n['un']],'max price sum',sum(n['price'] for n in nodes))
b=S['CookingManager']; q=lambda k:IT[k]
cook=[(q(a),q(c),int(h)) for a,c,h in re.findall(r'inputItem: key: (\w+) isBlock: 0 outputItem: key: (\w+) isBlock: 0 requiredHeatLevel: (\d)',b)]; fuel=[(q(a),int(h)) for a,h in re.findall(r'fuelItemKey: (\w+) outputHeatLevel: (\d)',b)]
mix=[]
for m in S['MixingManager'].split('inputItems:')[1:]:
    k=re.findall(r'key: (\w+)',m.split('_x59')[0]); mix.append((sorted(map(q,k[:-1])),q(k[-1])))
print(cook,fuel,mix); gate={u:i for i,n in enumerate(nodes) for u in n['un']}; print('recipes not in a tree',sorted({r[0] for r in rec if r[0] not in gate}))
W_,K_,G_=(rid('resource_'+k,0) for k in('wood','stick','glass'))          # added in Go Deep 0.1.8
rec=[r for r in rec if r[0] not in('achievements_board','research_tree')]+[('achievements_board',1,[[W_]*3,[K_,W_,K_]],''),('research_tree',1,[[W_]*4,[K_,W_,W_,K_],['',G_,G_,'']],'')]
json.dump(dict(nodes=nodes,rec=[r[:3] for r in rec],cook=cook,fuel=fuel,mix=mix),open('tech.json','w'))
