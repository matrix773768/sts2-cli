"""Measure code path through the real C engine on the existing F4 FULL receipts.
No recomputation of a decision. A packed quote timer overlaps encoding and forward.
It measures a subset of quotes. Do not add it or subtract it as if exclusive CPU."""
from nbase import *
from compactread import lazy
from ncp import csvtext
from concurrent.futures import ProcessPoolExecutor
import statistics
FOCUS={'P','W','N2816m28','N256m29','N384m10','N256m36b96'}
def inspect_ticket(a,x):
    w=a['world'];host=a['result']['host'];lanes=host['C_score'];pack=w['por']['pack']
    assert a['verification']=='FULL'and a['verified'] and w['nrestore']==x['restore']
    assert w['profile1']['actor_calls']==0
    costa=sum(d.get('c_encode_pack_other_ns',0)for d in lanes.values())/1e6
    costb=sum(d.get('c_forward_ns',0)for d in lanes.values())/1e6
    total=x['wall']*1000;paid=x['service']*1000
    h=Counter();byturn=defaultdict(set);allseen=set()
    for z in w['search_log']:
        local=set()
        if z['count']<2:continue
        for y in z['options']:
            if y['end'].get('terminal'):continue
            # Public endpoints only. We do not claim equivalence of the hidden worlds.
            b=raw(y['end'])
            t=z['turn']
            h.update(nonterm=1,repeat_root=b in local,repeat_turn=b in byturn[t],repeat_fight=b in allseen)
            local.add(b);byturn[t].add(b);allseen.add(b)
    raw_ms=sum(z['generation_ns']for z in w['search_log'])/1e6
    return dict(arm=x['arm'],cell=x['cell'],id=x['rank'],order=x['order'],n=1,
       strategy=x['cost']/1e6,worker=x['cpu']/1e6,wall=total,service=paid,finish=paid-total,
       batch=x['ccalls'],rows=x['crows'],decision=x['decisions'],steps=x['steps'],segments=raw_ms,
       restore=x['restore'][1]/1e6,encode=costa,forward=costb,c_wall=costa+costb,
       prefix=w['profile1']['prefix_ns']/1e6,quote_batches=pack.get('batches',0),quote_rows=pack.get('items',0),
       quote_pack=1000*pack.get('batch_seconds',0),
       nonterm=h['nonterm'],repeat_root=h['repeat_root'],repeat_turn=h['repeat_turn'],repeat_fight=h['repeat_fight'])
def check(job):
    m,ref,top=job
    p=T/'fixed/f4/receipts'/m[:2]/(m+'.gz')
    assert fh(p)==ref
    g=lazy(p)['items'];samples=[]
    for x,y in g.ranges:
        j=g.data.index(b',"ticket":',x,y)
        z=orjson.loads(memoryview(g.data)[x+8:j])
        if z['arm']not in FOCUS or z['rank']>top:continue
        v=orjson.loads(memoryview(g.data)[x:y])
        assert v['info']==z and z['master']==m
        item=inspect_ticket(v['ticket'],z)
        samples.append(item)
        del v
    return samples
def report(limit='1024'):
    p=T/'fixed/f4';n=int(limit)
    receipt=read(p/'verified.json')
    assert receipt['done']==fh(p/'done.gz')and not receipt['unresolved']
    names={q['master']for q in read(p/'matrix.gz')if q['rank']<=n}
    dig=read(p/'done.gz')['groups'];assert names<=set(dig)
    data=[]
    with ProcessPoolExecutor(5)as pool:
        for j,u in enumerate(pool.map(check,[(k,dig[k],n)for k in sorted(names)])):
            data+=u
            if j%100==0:print(now(),j,len(data),flush=True);guard()
    assert len({(u['arm'],u['id'])for u in data})==len(data)==n*len(FOCUS)
    rows=[]
    cols=[k for k in data[0]if k not in ('arm','cell','id','order','n')]
    for name in sorted(FOCUS):
        for region in ['all',*sorted({x['cell']for x in data})]:
            g=[x for x in data if x['arm']==name and(region=='all'or x['cell']==region)]
            res={c:statistics.fmean(v[c]for v in g)for c in cols}
            row=dict(arm=name,region=region,n=len(g),**res,total_ratio=res['c_wall']/res['wall'],
              duplicate=res['repeat_root']/res['nonterm']if res['nonterm']else None,
              per_call=res['c_wall']/res['batch'],per_row=res['c_wall']/res['rows'])
            rows.append(row)
            if region=='all':print(name,*(round(row[k],4)for k in ['wall','segments','encode','forward','total_ratio','rows','repeat_root','repeat_fight','quote_pack']))
    d=put(T/'fixed/f4/costs.gz',data)
    table=put(D/'C-COST.csv',csvtext(rows))
    put(D/'C-COST.json',dict(source=fh(p/'verified.json'),code=fh(Path(__file__)),rows=table,details=d,top=n,
       meaning='Mean ms/fight. strategy and worker are CPU. Other time items are wall. C_score covers actual worker. quote_pack only covers coalesced quote calls. Timings may overlap. Raw board duplicates on nonterminal deterministic menus with >=2 choices are an upper bound on repeat inputs; no tensor-cache saving inferred.'))
if __name__=='__main__':report(*sys.argv[1:])
