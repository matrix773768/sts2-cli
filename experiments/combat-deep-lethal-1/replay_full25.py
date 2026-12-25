"""Parallel, fail-closed keyed receipt reader, reconciled with the serial DEV reader."""
from cold_lethal import *
from concurrent.futures import ProcessPoolExecutor
def validate(job):
    p,i,m,files,s,plan,seed,domain=job
    c=Counter();group=[];keys=[]
    assert m==s['row']['world_key']==plan['m']
    start=s['force'];turn=s['pub']['board']['round']
    for h,digest in enumerate(files):
        f=p/'raw'/str(i)/(str(h)+'.gz');assert fh(f)==digest
        x=read(f);assert (x['index'],x['condition'],x['plan'],x['origin'])==(i,h,plan['h'],sig(s))
        key=int(sig(['DL1/full/v1',domain,s['row']['entry_key'],i,h])[:15],16)
        assert x['key']==key;keys.append(key)
        assert set(x['initial'])==set(x['final'])==set(plan['arms'])
        raws=x['receipts'];assert len({tuple(y['seq'])for y in raws})==len(raws)
        assert set(range(len(raws)))==set(x['initial'].values())|set(x['final'].values())
        for y in raws:assert y['value']['seed']==seed
        results=[settle(s,v)for v in raws];c.update(dict(physical=len(raws),logical=len(x['final']),unresolved=results.count(None)))
        for label,j in x['initial'].items():
            first=raws[j];assert plan['arms'][label]==first['seq']
            k=x['final'][label]
            if label in ('P','W') or not results[j]:assert k==j;continue
            w=first['value']['world'];obs={q['step']:q for q in w['night']};t=w['tape']
            at=len(start)+len(first['seq'])
            nxt=next((z for z in w['search_log']if z['step']>=at and obs[z['step']]['board']['round']>turn),None)
            protected=None
            if nxt is not None:
                b=obs[nxt['step']]['board']
                if not nxt.get('pending_root')and b['round']==turn+1 and sum(e['hp']>0 for e in b['enemies'])==1:
                    options=nxt['options']
                    wins=[q for q in options if q['end'].get('terminal')and q['end']['hp']>0]
                    idx=nxt.get('chance_override',nxt.get('chosen'))
                    if wins and (idx is None or options[idx]not in wins):protected=max(wins,key=lambda q:q['end']['hp'])
            if protected is None:assert k==j
            else:
                stop=nxt['step']
                assert k!=j and start+raws[k]['seq']==t[:stop]+protected['actions']
                assert results[k][1]==1 and results[k][0]==protected['end']['hp']
                after=raws[k]['value']['world']
                assert [o for o in w['night']if o['step']<=stop]==[o for o in after['night']if o['step']<=stop]
                c['rebind']+=1
        group.append([{label:results[j]for label,j in x[q].items()}for q in ('final','initial')])
    return [i,m,s['row']['entry_key'],group],c,keys
def main(tag,num):
    t=time.monotonic();p=D/tag;spec=read(p/'start.json');q=D/spec['plan'];prior=read(q/'verified.json');s=read(q/'start.json')
    assert fh(q/'frozen.gz')==prior['verified']==spec['pinned']and prior['keys']==fh(q/'keylist.gz')
    plans=read(q/'frozen.gz');roots=read(D/s['roster'])[:len(plans)]
    assert sig(roots)==s['root_hash']
    if spec['domain']=='confirm':
        lock=read(D/'lock.json')
        assert s['root_hash']==lock['roots']and s['ref']==lock['ref']and s['param']==lock['param']and spec['conditions']==lock['conditions']
    b=A/'combat-night-20261224/run01/pool/b2'
    assert fh(b/'map.gz')==read(b/'done.json')['donors'];inputs=read(b/'map.gz')
    jobs=[]
    for i,((m,files),root,r)in enumerate(zip(walk(p),roots,plans,strict=True)):
        assert len(files)==spec['conditions']
        jobs.append((p,i,m,files,root,r,inputs[m][2],spec['domain']))
    table=[];c=Counter();keys=set(read(q/'keylist.gz'))
    with ProcessPoolExecutor(max_workers=int(num))as pool:
        for row,counts,ids in pool.map(validate,jobs):
            for key in ids:assert key not in keys;keys.add(key)
            table.append(row);c.update(counts);c['keys']+=len(ids)
            if len(table)%100==0:print(tag,len(table),c['keys'],round(time.monotonic()-t,1),flush=True)
    assert c['keys']==len(plans)*spec['conditions']
    h=record(p/'scores.gz',table)
    report=dict(source=fh(p/'done.json'),keys=c,table=h,reader=fh(Path(__file__)),base=fh(H/'cold_lethal.py'))
    if spec['domain']=='dev':
        old=read(p/'verified.json')
        assert all(old[k]==report[k]for k in ('source','keys','table'))
        record(p/'dual.json',report)
    else:record(p/'verified.json',report)
    print('reconciled',tag,c,round(time.monotonic()-t,1))
if __name__=='__main__':main(*sys.argv[1:])
