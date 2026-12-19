"""Recompute single-arm outcomes from the independently validated native receipts."""
from common_p2 import *
from verify_or import validate_direct
from limit_audit import OPEN,evidence
from statistics import NormalDist,mean
from collections import Counter
from math import sqrt
from datetime import datetime,timezone,timedelta
import hashlib
def wilson(w,n):
    z=NormalDist().inv_cdf(.975)
    p=w/n
    d=1+z*z/n
    c=(p+z*z/(2*n))/d
    r=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [c-r,c+r]
def readback():
    cfg=verify_lock()
    prod=load(O/'confirm.json')
    assert [r[0] for r in prod['rows']]==[s for s in cfg['seeds'] if s!=OPEN]
    closed={r[0]:r for r in prod['rows']}
    assert len(set(cfg['seeds']))==1024 and not (O/'stop').exists()
    assert load(O/'lock.json')==load(OUT/'lock.json')
    old=load(O/'prior.json')['reserved']
    reserved=load(O/'reservation.json')['reserved']
    assert [x['seed'] for x in reserved]==cfg['seeds']
    prior={i for x in old for i in [x['low32'],x['seed']]}
    prior.update(load(CO/'reserved.json.gz'))
    from od_ids import canon
    for x in reserved:
        assert canon(x['seed'])==x
        assert {x['seed'],x['low32']}.isdisjoint(prior)
        prior.update([x['seed'],x['low32']])
    counts=Counter()
    records=[];entries=[];blocks=[]
    for i in range(0,1024,64):
        name=f'{i:04d}'
        src=O/'blocks'/(name+'.json')
        aud=O/'audit'/(name+'.gz')
        p=O/'parity'/(name+'.json')
        b,t,z=map(load,(src,aud,p))
        assert t['bound']==digest(src) and z['source']==digest(aud)
        for k,h in z['code'].items():assert digest(R/'engine/OuterRoute'/k)==h
        assert b['rows']==[closed[s] for s in cfg['seeds'][i:i+64] if s!=OPEN]
        for ref,v,m in zip(b['rows'],t['rows'],z['rows'],strict=True):
            s=ref[0]
            raw=O/'confirm'/f'{s}-P2.gz'
            assert ref[2]==digest(raw)==v['sha256'] and raw.stat().st_size==ref[3]
            a=load(raw)
            assert s==a['seed']==v['seed'] and a['arm']==ref[1]=='P2'
            assert a['signature']==v['signature'] and a['status']==v['status']
            assert m==[s,len(a['model_requests']),sig(a['model_requests'])]
            binary,tally=validate_direct(a)
            for k,x in binary.items():assert x==v[k]
            assert a['result']['invalid']==0
            counts.update(tally)
            for k in 'bc':assert v[k]==tally[k]
            assert v['fights']==tally['battles']
            assert all('relative' not in d for d in a['model_requests'])
            if s in cfg['seeds'][::128]:print('verified through',i,flush=True)
        records.extend(t['rows'])
        entries.extend(t['entries'])
        blocks.append(dict(first=i,n=len(t['rows']),seconds=b['end']-b['start'] if not b.get('resumed') else None,block=digest(src),
                           readback=digest(aud),decisions=digest(p),parity_s=z['wall']))
    assert len(records)==1023
    prefix,entry,tally=evidence()
    records.insert(cfg['seeds'].index(OPEN),prefix)
    entries.append(entry)
    counts.update(tally)
    assert [r['seed'] for r in records]==cfg['seeds']
    for act in [1,2]:
        g=[x for x in entries if x['act']==act]
        assert len(g)==len({x['seed'] for x in g})==sum(v[f'reach{act}'] for v in records)
        assert sum(x['win'] for x in g)==sum(v[f'clear{act}']==1 for v in records)
    data={}
    for act in [1,2]:
        entered=len(records) if act==1 else data['1']['clear']
        key=str(act)
        terms=['reach','clear','elite','won_elite','camp','rest','smith','route_switch','rest_switch']
        data[key]={k:sum(v[k+key] for v in records if v[k+key]!='?') for k in terms}
        r=data[key]
        missing=sum(v['clear'+key]=='?' for v in records)
        r.update(entered=entered,p=r['clear']/len(records),wilson=wilson(r['clear'],len(records)),
                 unknown=missing,bounds=[r['clear']/1024,(r['clear']+missing)/1024],
                 known_p=r['clear']/(1024-missing),known_ci=wilson(r['clear'],1024-missing),
                 conversion=r['clear']/r['reach'])
        for field in ('hp','cap','pot','up','relics','finish'):
            r['boss_'+field]=mean(b[field] for b in entries if b['act']==act)
    assert sum(v['status']=='Boss2Clear' for v in records)==data['2']['clear']
    assert len(entries)==data['1']['reach']+data['2']['reach']
    dep={f.relative_to(R).as_posix():hashlib.sha256(f.read_bytes().replace(b'\r\n',b'\n')).hexdigest()
         for f in sorted((R/'engine/OuterRoute').glob('*.py'))}
    cost=sum(v['cpu'] for v in records)/1e9
    secs=prod['stop']-min(load(p)['start'] for p in (O/'sessions').glob('*.json'))
    summary=dict(base=cfg['base'],arm='P2',assigned=1024,verified=len(closed),verified_tapes=len(records),
                 unknown=1,action_limits=[OPEN],acts=data,entries=len(entries),
                 proof_counts=dict(counts),lock=digest(O/'lock.json'),parity_worlds=len(records),
                 public_decisions=sum(v['calls'] for v in records),planned=sum(v['planned'] for v in records),
                 cpu_s=cost,decision_s=sum(v['ns'] for v in records)/1e9,production_s=secs,q=len(records)/secs,
                 deployment=dep,combat=cfg['combat'],primary=cfg['primary'],confirmation=digest(O/'confirm.json'),
                 source=digest(U/'closed.json'),table=digest(D/'results/updated.json.gz'),prior=cfg['prior'])
    return summary,records,entries,blocks
def main():
    info,data,entries,blocks=readback()
    if sys.argv[1]=='publish':
        for file,rows in [('settled',data),('entries',entries),('blocks',blocks)]:
            csvsave(OUT/(file+'.csv'),rows)
        put(OUT/'confirmation.json',info)
    else:
        assert load(OUT/'confirmation.json')==info
    print(info['acts'],info['q'],info['public_decisions'],info['proof_counts'])
if __name__=='__main__':main()
