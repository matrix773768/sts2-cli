"""Re-score replication columns with actual cold predictions, no re-selection."""
from lab121 import *
from frozen121 import ci
import numpy as np
V=W/'v4'
def paired():
    ret={};valid=read(V/'audit/p4replicate.gz')['rows']
    old={u['root']:u for u in read(V/'audit/p4dev.gz')['rows']}
    for seed in (120,121,122):
        base=read(V/f'learn/stats{seed}.gz')
        bykey={x['k'][2]:x for x in base['samples']}
        rows=[]
        for u in valid:
            k=u['root'];item=bykey[k];scale=np.array(item['units'])
            assert len(u['worlds'])==24 and u['qa']==old[k]['qa']
            assert not set(x[0]for x in u['worlds']).intersection(x[0]for x in old[k]['worlds'])
            def rebuild(z):
                values=[]
                for y in z['worlds']:
                    row=np.zeros(3)
                    if y[2]:row+=[1,y[3],y[3]**2]
                    if y[4]:row-=[1,y[5],y[5]**2]
                    values.append(row/scale)
                m=np.asarray(values)
                eps=np.maximum(.01,m.std(axis=0,ddof=1)*1.5/math.sqrt(len(m)))
                d=m.mean(0)
                return d,eps,np.where(abs(d)>eps,np.sign(d),0)
            d,e,direction=rebuild(u);prior=rebuild(old[k])
            active=direction*prior[2]>0
            estimate=np.array(item['test'])
            difference=estimate-d
            rows.append(dict(k=k,id=item['k'][0],source=u['source'],task=u['task'],donor=u['donor'],delta=d,units=scale,physical=d*scale,principal=prior,
                event=active,forecast=estimate,err=abs(difference),score=abs(difference).mean(1),band=e,
                reverse=np.sign(estimate)*direction<0,decided=(abs(estimate)>e)&(np.sign(estimate)*direction<0)))
        out={}
        for label in ('screened','confirmed','R1','R2','R3','R4'):
            a=[v for v in rows if label=='screened'or (v['event'].any()and label in ('confirmed',v['task']))]
            t=np.stack([y['score']for y in a]);donors=[v['donor']for v in a]
            out[label]=dict(count=len(a),zero=np.mean(np.abs([v['delta']for v in a])),mean=t.mean(0),delta=ci(t[:,3]-t[:,2],donors),
               reverse=np.sum([v['reverse'][-1]for v in a],0),decided=np.sum([v['decided'][-1]for v in a],0))
        assert out['confirmed']['count']==16
        ret[seed]=dict(all=rows,metrics=out)
        print(seed,out['screened'],out['confirmed']['mean'],flush=True)
    save(V/'audit/challenge.gz',ret)
def strata():
    seq=[];keys=read(V/'audit/split.gz')['registries']
    streams={int(k)for k in keys};live=set();confirm=set()
    for p in (W/'decisions').glob('*'):
        v=read(p)
        for r in v['arms'].values():
            for t in r['trace']['f6']['result7']['steps']:live.update(x[0]for x in t['job']['keys'])
            for rec in r['evidence']:
                if rec['sim']:live.add(rec['sim']['key'])
    for v in read(W/'rosters/accept.gz'):
        assert not confirm.intersection(v['seeds'])
        confirm.update(v['seeds'])
    for r in read(W/'rosters/dev.gz')+read(W/'rosters/train.gz'):streams.add(r['screen'])
    assert not (confirm&streams or confirm&live or live&streams)
    for p in sorted((V/'panel/dev').glob('*.gz')):
        f=read(p);k=f['id']
        for z in f['extra']:
            acts=z['trace']['trail'][z['i']:]
            if not any(x[0]['op']=='returning'and x[1]['hit']for x in z['labels']):continue
            states=[]
            for y in acts:
                assert y['m'][y['a']]=='EndTurn'
                activated=[e for e in [*sum([u[1] for u in y['cuts']],[]),*y['events']]if e[0]=='launch121']
                states.append([y['ids'],[e['hp']for e in y['b']['enemies']],y['b']['hp'],activated])
            seq.append([k,z['key'],z['i'],states])
    assert len(seq)>=2
    save(V/'audit/streams.gz',dict(live=sorted(live),dev=sorted(streams),confirmation=sorted(confirm),returns=seq))
if __name__=='__main__':paired();strata()
