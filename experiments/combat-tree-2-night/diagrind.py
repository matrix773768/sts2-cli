"""Validate the prefix property of the transaction stream on fresh calls."""
from crown import *
from statistics import median
BUDGETS=[1,6000,24000,58000,100000,240000,640000]
def gap(y,v):
    d=decode(v);j=d['j'];f=v['F'][j];a=v['last']
    m=v['V'][0][-1];b=a[7]
    assert j==a[6] and d['quote']==a[8]
    assert 0<=b<len(v['F'])
    return dict(initial=m,m=d['m'],first=d['extra_first']/1e6,update=v['count'],root=j,second=b,gap=a[9]/1e9,
       word=' '.join(map(str,d['word'].to_bytes(d['length'],'little'))),plan=' '.join(map(str,code(f))),
       base=f[8]/1e9,price=d['quote']/1e9,real=y[j],real_next=y[b],best=min(y[:d['m']]),regret=y[j]-min(y[:d['m']]),
       added=int(j>=m),open=d['finished'],issue=d['issue'],rollbacks=d['failed'],work=d['extra_fuel']/1e6,
       root_gen=v['V'][0][3]/1e6,refine=v['V'][0][4]/1e6,deeper=v['V'][0][5]/1e6,
       broaden=v['J2'][0][8]/1e6,raw=d['raw'],dfs=d['extra_dfsEdges'],por=d['extra_pEdges'],calls=d['calls'],
       widen=v['J2'][0][5],generation=d['generate']/1e6,labour=d['total']/1e6)
def classify(q,s,m,prev):
    root=s[4]
    fresh=root>=m and len(q)>len(prev)
    if fresh:kind='proposal'
    elif s[8]or s[9]:kind='closure'
    elif s[0]==5:kind='inner.new'
    elif s[0]==2:kind='refine'
    elif s[0]==1 and s[3]>0:kind='deeper'
    else:kind='root.law'
    return kind
def collectroot(r,tag,folder,config):
    k=r['rank'];file=f'{folder}/{k}.gz'
    if (OUT/file).exists():return
    records=[];prev=None; prev2=None
    for b in BUDGETS:
        cfg=replace(config,fuel=b)
        with service(tag)as h:v=quote2(h,r,cfg,65)
        event=v.pop('U');source=v.pop('R2')
        assert len(event)==len(source) and all(q[0]==t[0]for q,t in zip(event,source))
        if prev is not None:
            assert prev==event[:len(prev)] and prev2==source[:len(prev2)],(k,b)
        prev=event;prev2=source
        v.update(count=len(event),last=event[-1],signature=sha(raw([event,source])),budget=b)
        records.append(v)
    t=get('label/'+k+'.gz')
    # Additional continuation tickets are generated only after the choices.
    with service(tag)as h:
        x=quote2(h,r,cfg,32,n=get(DEV)['labels'],shift=t['salt'])
        assert x['F']==records[-1]['F']
    all_cost=ys(x)
    valid=[i for i,y in enumerate(zip(*all_cost))if min(y)>=0]
    assert valid
    y=[fmean(q[i]for i in valid)for q in all_cost]
    for v in records:
        assert [q[:9]for q in x['F'][:len(v['F'])]]==[q[:9]for q in v['F']]
        gap(y,v)
    save(file,dict(rank=k,series=records,events=event,source=source,Y=x['Y'],values=y,valid=valid,salt=t['salt']))
    print(k,len(event),len(valid),[d['last'][6]for d in records],flush=True)
def run(tag=TAG,folder='ladder',role='tune',n='3'):
    config=limb()
    rows=rootset(role)
    keep(folder+'/spec.json',dict(engine=pin(executable(tag)),role=role,tag=tag,configuration=asdict(config),
        budgets=BUDGETS,keys=[r['key']for r in rows],label=get(DEV)['label_salt']))
    def call(i,j,r):collectroot(r,tag,folder,config)
    parallel(enumerate(rows),int(n),call)
def pilot():
    for r in rootset(['30210','163','21450','5777']):collectroot(r,TAG,'ladder',limb())
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
