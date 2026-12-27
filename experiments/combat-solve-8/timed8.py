"""Prospective Timed laps. Each row is written once. Warmup has no vote."""
from cohort8 import *
from match8 import receipt,drive,Life,NS
from pw8 import Pair
from battles import verify_physical
import traceback
def init(label,tag,arm,scan,size='48'):
    assert not (Z/'freeze.json').exists()
    v=list(pack(scan));pool=[t for t in v if not t['held']];assert int(size)>=8
    n=int(size)
    src=group(pool,n*3//4,n-n*3//4)
    used=set(t['key']for t in src)
    root=next(t for t in pool if t['key']not in used and t['old'])
    assert label.startswith('dry')
    save(f'schedule/{label}.json',dict(scan=scan,rows=[root]+src,dry=tag,arm=arm))
def locked(label):
    rows=preflight()
    schedule=read(Z/f'schedule/{label}.json')
    if label.startswith('dry'):
        assert not (Z/'freeze.json').exists()
        tag=schedule['dry'];arm=schedule['arm'];scan=schedule['scan']
    else:
        assert label in ('transfer','balance')
        c=verify();tag,arm,scan=c['tag'],c['arm'],c['scan']
    ref={t['rank']:t for t in pack(scan)}
    pool={r['rank']:r for r in rows}
    taken=schedule['rows']
    assert schedule['scan']==scan and not taken[0]['held']and len(set(t['key']for t in taken[1:]))==len(taken)-1
    for j,t in enumerate(taken):
        assert t==ref[t['rank']]
        if label.startswith('dry'):assert not t['held']
        if j and label=='transfer':assert t['held']and not t['prior']
    return tag,arm,taken,[pool[t['rank']]for t in taken]
def needs_repeat(result,arm):
    # Durations in nanoseconds, with a large elapsed-vs-CPU discrepancy
    # as a predeclared scheduling anomaly on the wall-time critical path.
    if any(k not in result or not result[k].get('clock')for k in ['P',arm]):return False
    p=result['P']['clock'];m=result[arm]['clock']
    return (p['wall']<20_000_000 or m['wall']<=0 or m['wall']>=15*p['wall'] or
            any(t['wall']>100_000_000 and t['wall']-t['cpu']>max(80_000_000,t['wall']*.4)for t in (p,m)))
def trial(base,observe,cold,u,tag,x,r,order,arm):
    results={}
    # The bound request is external input to both timers. Assert both
    # reconstruct the same native prefix and seed before starting either.
    b=base.entry(x)
    for k in order:
        z={}
        try:
            if k in ('P','W'):z=base.fight(b,k)
            else:
                assert k==arm
                z=drive(observe,x['request'],u,k,quote)
            if not z.get('error'):
                stamp=NS();receipt(cold,x,z);z['receipt_ns']=NS()-stamp
                assert z['hashes'][0]==r['public']
                if k==arm:
                    assert z['paid']==z['bills']and z['quotes']and z['off']==0
                    before=NS()
                    z['full']=verify_physical(cold,x['request'],dict(tape=z['tape']))
                    assert z['full']['loss']==z['loss'] and z['full']['settled']==z['settled']
                    assert z['full']['dead']==int(z['death'])
                    z['full_ns']=NS()-before
        except Exception:z.update(error=traceback.format_exc()[-1600:])
        if z.get('error')and u.p.poll()is not None:u.__init__(tag)
        results[k]=z
    return results
def run(label,limit='99999'):
    bind8()
    tag,arm,taken,rows=locked(label)
    dest=Path('paired')/label;warm=(Z/dest/'0.gz').exists()
    order=('P' if label=='balance'else 'PW')+arm
    out=[j for j in range(1,len(rows))if not (Z/dest/f'{j}.gz').exists()][:int(limit)]
    if not out:return
    when=NS()
    base=Pair();observe=Life();cold=Probe('g3')
    try:
        with worker8(tag)as u:
            s=NS()
            print('start',tag,label,arm,len(out),out[0],timestamp())
            seen=Counter();cnt=bad=again=0
            todo=[0]+out
            for i in range(0,len(todo),96):
                chunk=todo[i:i+96]
                data=actual([rows[j]for j in chunk])
                for j in chunk:
                    r=rows[j]
                    key0=key(r);assert key0==taken[j]['key']
                    x=data[r['entry']]
                    seq=order[j%len(order):]+order[:j%len(order)]
                    results=trial(base,observe,cold,u,tag,x,r,seq,arm)
                    info=dict(key=key0,label=label,schedule=label,tag=tag,order=seq,results=results)
                    if j==0:
                        info.update(service_ns=s-when,prewarm_ns=NS()-s)
                        assert not any(z.get('error')for z in results.values()),[z.get('error')for z in results.values()]
                    elif needs_repeat(results,arm):
                        sub='P'+arm if seq.index('P')>seq.index(arm)else arm+'P'
                        info.update(repeat=trial(base,observe,cold,u,tag,x,r,sub,arm),repeat_order=sub);again+=1
                    name=dest/f'{j}.gz'if j or not warm else Path('warm')/f'{label}-{time.time_ns()}.gz'
                    save(name,info)
                    if j:
                        cnt+=1
                        for k,z in results.items():
                            if z.get('error'):
                                if bad<16:print('fault',j,k,z['error'].strip().splitlines()[-1][:110],flush=True)
                                bad+=1
                            else:seen[k]+=z['clock']['wall']
                    if cnt and (cnt%64==0 or j==out[-1]):
                        print('timed',label,cnt,j,bad,again,{k:round(v/1e9,2)for k,v in seen.items()},round((NS()-s)/1e9,2),timestamp(),flush=True)
    finally:observe.close();cold.close()
if __name__=='__main__':
    label,*rest=sys.argv[1:]
    if label.startswith('dry')and rest:init(label,*rest);rest=[]
    run(label,*rest)
