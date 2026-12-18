"""Verify every selected turn against the original public trajectory and audit receipts."""
from session import *
from dataset import Dataset
from concurrent.futures import ProcessPoolExecutor
from library import digest,split,public_fields,valid_c
from rp_history import expand
def task(work):
    guard()
    ref,pins=work
    v=Dataset();f=v.fights;p=v.points
    counts=Counter()
    for ip,r in pins:
        raw=read(open_pin(r))
        assert raw['kind']=='fresh' and raw['encoder']==sha(REPO/'engine/CombatValue/encode.py')
        data=obj(open_pin(raw['public']));a=obj(open_pin(raw['index']))
        proof=obj(open_pin(raw['extra']['bundle']))
        cards=data['cards']
        lo=np.searchsorted(f['shard'],ip);hi=np.searchsorted(f['shard'],ip+1)
        assert len(a['fights'])==len(data['fights'])==hi-lo
        for j,(x,y) in enumerate(zip(a['fights'],data['fights'],strict=True)):
            if x['room'] not in TIERS or not x['C']:continue
            z=f[j+lo]
            assert x['policy']=='P0' and x['act']==2 and x['seed']==z['seed'] and x['partition']==split(x['seed'])
            assert x['partition']==v.label('split',z['split']) and x['TD'] and len(y['cs'])==x['C']==z['n']
            seed,ix,h=a['parents'][x['receipt']];source=proof[ix]
            assert source['seed']==x['seed']==seed and source['verification']=='FULL'
            assert x['Y']==z['y'] and x['win']==bool(x['Y']>0)
            assert [v0[0] for v0 in y['actions']]==source['tape'][x['entry_step']:x['last']+1]
            deck=[cards[k] for k in y['permanent']['deck']]
            prev=x['entry_step']-1
            for k,(step,b,_) in enumerate(y['cs']):
                r0=int(z['off'])+k;point=p[r0]
                assert prev<step<=x['last'] and b['turn']==k+2 and valid_c(b)
                assert point['battle']==j+lo and step==point['step'] and x['Y']==point['y'] and b['hp']==point['h']
                assert point['next']==(-1 if k==x['C']-1 else r0+1)
                obs=expand(b,cards)
                assert public_fields(obs) and digest([obs,deck])==point['obs'].tobytes().hex()==x['obs'][k]
                prev=step
            counts['fights']+=1;counts['C']+=x['C']
    return ref,counts
def run():
    v=Dataset();records={r['path']:r for p in (X/'validation/fresh').glob('*.json') for r in read(p)['parts']}
    items=[(i,r) for i,r in enumerate(v.index['shards']) if r['path'] in records]
    assert len(items)==len(records)==4000 and all(records[r['path']]==r for i,r in items)
    c=Counter();audit=[]
    with ProcessPoolExecutor(3) as proc:
        for start,stats in proc.map(task,[(i,items[i:i+50]) for i in range(0,len(items),50)]):
            c.update(stats);audit.append([start,stats])
            if len(audit)%10==0:print(len(audit),c,flush=True)
    assert c=={'C':274401,'fights':70235}
    print(put(R/'raw-proof.json',dict(parts=sig(items),counts=c,audit=audit,source=pin(RELEASE),at=stamp())))
if __name__=='__main__':run()
