"""Descriptive within-menu diagnostics only. All target comparisons exclude
incomplete candidate pairs. Terminal prices are known exactly."""
from series3 import *
from itertools import groupby
def study():
    src=rows('full')
    cfg=design()
    ops=['bank','F2','G2','F3','G3a','G3b','G3c']
    orders=[('F2','G2'),('G2','F3'),*[(a,b) for a,b in zip(['F3']*3,ops[4:])]]
    out=[]
    costs=Counter()
    missing=Counter()
    aliases=Counter()
    for k in range(cfg['workers']):
        a=np.memmap(OUT/f'full/bank/{k}.f32',dtype='<f4',mode='r').reshape(-1,373)
        off=0
        for pack in zip(*[readlog(OUT/'full'/op,k) for op in ops],strict=True):
            b=pack[0]
            row=src[b['index']]
            role=row['split']
            costs[('roots',role)]+=1
            costs[('menus',role)]+=len(b['M'])
            for idx,items in groupby(zip(*(v['F'] for v in pack),strict=True),key=lambda l:l[0][0]):
                batch=list(items)
                if not b['M'][idx][9]:continue
                fees=np.array([v[0][4] for v in batch],float)
                key={}
                valid=[]
                best=b['M'][idx][-1]
                for j,group in enumerate(batch):
                    assert all(action[:7]==group[0] for action in group)
                    if not group[0][6]:
                        key[j]=a[off,16:].tobytes()
                        off+=1
                    if all(-1 not in action[7:] for action in group):valid.append(j)
                costs[('choice',role)]+=1
                costs[('nonterminal',role)]+=len(key)
                costs[('collision',role)]+=len(key)-len(set(key.values()))
                conflict=defaultdict(dict)
                for op,ix in zip(ops[1:],range(1,len(ops))):
                    for j,x in key.items():
                        vals=batch[j][ix][7:]
                        if -1 in vals:continue
                        y=sum(vals)/len(vals)
                        if x in conflict[op] and abs(conflict[op][x]-y)>=1:
                            aliases[op,role]+=1
                            break
                        conflict[op].setdefault(x,y)
                if not role or len(valid)<2:continue
                data={op:np.array([v[i][7:] or [0]*cfg['tickets'] for v in batch],float) for i,op in enumerate(ops) if i}
                for left,right in orders:
                    if len(valid)!=len(fees):continue
                    p,q=data[left],data[right]
                    x=p.mean(axis=1)+fees
                    y=q.mean(axis=1)+fees
                    s=int(x.argmin());t=int(y.argmin())
                    out.append(dict(left=left,right=right,different=int(s!=t),abs=float(abs(y-x).mean()),
                      gain=float((x-y).mean()),common=float((x-y).std()),mu=float(x[0]-y[0]),
                      parent=float(x[best]-y[best]),split_change=int((p[:,:4].mean(1)+fees).argmin()!=(p[:,4:].mean(1)+fees).argmin()),
                      spread=float(((p[:,:4].mean(1)-p[:,4:].mean(1))).std())))
        assert len(a)==off
    rows3=[]
    for left,right in orders:
        z=[r for r in out if r['left']==left and r['right']==right]
        rows3.append(dict(left=left,right=right,n=len(z),**{k:mean(r[k] for r in z) for k in list(z[0])[2:]}))
    table('LABEL_SHIFT.csv',rows3)
    table('COLLISIONS.csv',[dict(split=['fit','tune'][i],**{k:v for (k,j),v in costs.items() if i==j},
           **{op:aliases[op,i] for op in ops[1:]}) for i in range(2)])
    print('observed empirical flip and same-teacher control',[(r['left'],r['right'],r['n'],round(r['different'],4)) for r in rows3])
def masks():
    cfg=design();src=rows('full');out=[]
    logs={arm:get('full/'+arm+'/receipt.json')['counts'] for arm in ['F2','G2','F3','G3a','G3b','G3c']}
    required=needed()
    bank={r['index']:r for r in records('full','bank') if any(b[9] for b in r['M']) and r['index'] in required}
    for gen in '23':
        for seed in cfg['seeds']:
            w='G1' if gen=='2' else 'G2'+seed
            pair=get(f'full/paired{gen}{seed}.json')
            arms=['F'+gen,'G'+gen+(seed if gen=='3' else '')]
            prev=Counter()
            with service('reader',w) as h:
                for i,m,j,u,v in pair['masks']:
                    b=bank[i]
                    vals=[item for q in b['M'] for item in [q[3],0]]
                    z=send(h,'bank',src[i],b['salt'],1,0,len(b['M']),*vals)
                    prev['parent']+=int(j==z['K'][m][3])
                    prev['mu']+=int(j==0)
                    prev['left']+=u
                    prev['right']+=v
                    prev['both']+=u*v
            assert prev['left']==logs[arms[0]]['mask'] and prev['right']==logs[arms[1]]['mask']
            assert prev['mu']==pair['stats']['missing_anchor']
            out.append(dict(gen=gen,chain=seed,parent=w,missing=prev['parent'],anchor=prev['mu'],common=prev['both'],**pair['stats']))
    table('MASKS.csv',out)
    print('parent masks',[v['missing'] for v in out])
def needed():
    return {i for g in '23' for s in 'abc' for i,*v in get(f'full/paired{g}{s}.json')['masks']}
if __name__=='__main__':
    if 'study' in sys.argv:study()
    if 'masks' in sys.argv:masks()
