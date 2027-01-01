"""Produce P2, P3, G, Z and MC from the same observed object but separate projections."""
from lab11 import *
from public11 import *
def answers(item):
    o=item['d'];b=o['board'] if o else None
    valid=bool(b and not b['choice']and b['enemies'] and all(0<e['hp']<1000000 for e in b['enemies'])
            and not any(item['n'][2:])and item['n'][0])
    legal=[];features=[]
    if valid:
        for i,a in enumerate(o['menu']):
            if i==o['mask']or not a.startswith('PlayCard'):continue
            hand=int(a.split('hand_idx: ')[1].split(',')[0])
            t=int(a.split('Some(')[1].split(')')[0])if 'Some('in a else -1
            legal.append(i)
            features.append((len(b['enemies'])+hand,t+1))
        if len(legal)>24 or any(k>=CAP for k,_ in features):valid=False
    labels=[];w=np.zeros((len(questions(item['c'])),24),np.int8)
    act=np.zeros((24,2),np.int16)
    if valid:
        assert len(legal)==item['n'][0]-sum(len(y[0])>1 for y in item['paths']) or item['n'][0]>=len(legal)
        act[:len(legal)]=features
    for iq,(dam,blk,res)in enumerate(questions(item['c'])):
        good=[y for y in item['paths']if y[1]>=dam and y[2]>=blk and y[3]>=res]
        amount=max((y[2]for y in good),default=0)/15
        labels.append([int(bool(good)),amount,amount**2,int(valid)])
        if valid:
            first={y[0][0]for y in good}
            assert first<=set(legal)
            w[iq,:len(legal)]=[1 if i in first else -1 for i in legal]
    return labels,w,act
def process(z):
    trail=z['trail'];cuts=z['cuts']
    total=0;events=[]
    by={}
    for i,a in enumerate(cuts):by.setdefault(a['i'],[]).append(i)
    for i,(_,ev)in enumerate(trail):
        for k in by.get(i,[]):
            c=cuts[k];events.append(total+sum(max(0,x-y) for x,y in ev[:c['before']]))
        total+=sum(max(0,x-y)for x,y in ev)
    y=z['end']
    for i,a in enumerate(cuts):
        c=a['c'];assert c['phase']=='PlayerTurnStart'and not c['terminal']
        label=[]
        for k in (1,2,4):
            j=i+k;alive=j<len(cuts)
            u=cuts[j]['c']if alive else None
            due=(events[j]if alive else total)-events[i]
            front=min(500,max(0,u['enemies'][0]['hp'])) if alive and u['enemies'] else 0
            label.extend([due/25,(u['hp']if alive else y)/80,float(alive),front/150])
        yield a,label
def files(g,stage):
    paths=[('T',W/'rep'/g)]
    if stage not in ('pilot','scale'):paths+=[('N',W/'native/N'/g),('G',W/'native/G'/g),('N',W/'native/S'/g),('V',W/'native/Vtrain'/g)]
    for name,p in paths:
        for f in sorted(p.glob('*.gz')):yield name,f
def build(g,stage='main'):
    start=time.monotonic()
    batch=defaultdict(list);metadata=[];tot=Counter();ids=set();don=set();states=set();seen=set()
    def push():
        if not batch['c']:return
        for k in ['c','d']:
            a,b,q=pack(batch[k],tot)
            batch[k+'x'].append(a);batch[k+'z'].append(b)
            if k=='c':batch['qs'].append(q)
            batch[k].clear()
    for root,(name,p)in enumerate(files(g,stage)):
        if stage in ('pilot','scale')and root>=230:break
        if root%100==0:print(g,root,tot['C'],flush=True);guard(False)
        x=read(p);don.add(x['donor']);ids.add(x['id'])
        for row in x['rows']:
            tot['traj']+=1
            for j,(a,label) in enumerate(process(row)):
                c=a['c'];d=a['d']
                ans,w,act=answers(a)
                v=ans[0][-1]
                batch['c'].append(c);batch['d'].append(d['board'] if d else c)
                batch['Y'].append([row['end']/80,*label])
                batch['action'].append(act);batch['good'].append(w);batch['F'].append(ans)
                batch['info'].append([root,row['a'],row['u'],j,int(name=='T'),len(row['cuts']),int(name=='N')])
                k=orjson.dumps(c,option=orjson.OPT_SORT_KEYS)
                sh=hashlib.sha256(k).hexdigest()[:24];states.add(sh)
                metadata.append([p.stem,x['id'],x['donor'],name,row['a'],row['u'],j,sh])
                tot['C']+=1;tot['valid']+=v;tot['edges']+=a['n'][0];tot['trials']+=a['n'][1]
                tot['unsupported']+=a['n'][2];tot['capped']+=a['n'][3]
                tot['W']+=int(((w.max(1)>0)&(w.min(1)<0)).sum())
                tot[name]+=1
                if len(batch['c'])==256:push()
    push()
    arrays={k:np.concatenate(v) if k in ('cx','dx','cz','dz','qs') else np.asarray(v) for k,v in batch.items() if k not in ('c','d')}
    dest=W/'tensors'/stage
    dest.mkdir(parents=True,exist_ok=True)
    for k,x in arrays.items():
        x=x.astype(np.float32)if x.dtype==np.float64 else x
        with (dest/f'{g}_{k}.npy').open('xb')as fp:np.save(fp,x)
    store(dest/f'{g}.gz',metadata)
    stats=dict(tot=tot,donors=len(don),states=len(states),fights=len(ids),seconds=time.monotonic()-start)
    print(stats,flush=True)
    log(H/f'{stage}{g}.json',stats)
if __name__=='__main__':build(*sys.argv[1:])

