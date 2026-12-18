"""Cold verifier. Recreate native FULL and all B receipts and independently replay the physical observer."""
from entrance import *
from concurrent.futures import ProcessPoolExecutor
from statistics import fmean
from observe import paths
from rp_fight import setup as setup_f
import rp_fight as runner
def setup(phase):
    global nv,frozen
    if phase=='main':
        from rp_repair import setup_clean
        setup_clean()
    else:setup_f()
    nv=runner.nv
    frozen=dict(read(Z/'fixtures.json')['selected'])
def check(ref):
    x=load(ref);t=x['assignment'];cpu=runner.meter()
    if x['status']!='FULL':
        assert x.get('failure')
        return dict(id=t['unit'],status=x['status'],full=0,nested=0,cs=0,cpu=0)
    q,m,_=material(t)
    assert x['source']==m
    runner.slot.write_bytes(packed(q))
    pre=x['pre'];a=x['answer'];w=a['world'];v,=w['settled'];info=a['info']
    assert a['tensor']==WEIGHT['hash'] and a['version']==W and a['certified'] and info['arm']=='B2-NBC'
    assert w['status'] in ('Death','BattleVictory') and not info['invalid'] and not info['c_receipts']
    assert w['status']==('BattleVictory' if v['win'] else 'Death')
    assert v['hp']==a['summary']['Y'] and (v['hp']>0)==v['win']
    assert a['resource_proof']['end']==w['ov_end'] and a['summary']['potions']==v['potions']
    assert w['audit_root_public']==dict(board=pre['opening'],deck=pre['entry']['deck'],masked=pre['mask'],menu=pre['legal'])
    assert pre['entry']==w['ov_fights'][0]['entry'] and pre['fields']['enc']==[v['enc'],'Boss',2]
    assert sig(sorted(pre['fields']['cards']))==m['canonical'] and sig(pre['fields']['cards'])==m['ordered']
    prefix=[] if q['standard'] else q['prefix']
    job=dict(nv.fight_job(q['seed'],prefix,dict(enc=v['enc'],room='Boss',floor=31,boss=2)),act=2,
             record=True,extended=True,audit_root_public=True,ov_record=True)
    expected=nv.actual_fight_proof(job,v,nv.LAB.proof)
    assert expected==a['proof']
    req=[];old=[];logs={s['step']:s for s in w['search_log']}
    assert len(logs)==len(w['search_log'])
    for rec in info['b_receipts']:
        i=rec['step'];root=nv.make_root(job,prefix+w['tape'][:i]);samples=rec['samples']
        assert len(samples)==2 and [r['key'] for r in samples]==nv.first_world_key(q['seed'],len(prefix)+i)
        assert all(s['verified'] and not s.get('failure') for s in samples)
        for s in samples:
            old.append(s.pop('proof'));del s['verified'];req.append((s,nv.proof_job(root,s)))
        qt=fmean(s['quote'] for s in samples)
        assert qt==rec['quote'] and rec['applied']==(logs[i]['scores'][rec['chosen']]-qt>1)
    if req:nv.LAB.audit.verify(req)
    assert all(row['verified'] and row['proof']==h for (row,_),h in zip(req,old,strict=True))
    assert len(req)==a['conditional']['submitted']==a['lanes'].get(W+'/2/Boss/inner',0)
    assert all(k.startswith(W+'/2/Boss/') for k in a['lanes'])
    assert a['adapted'].get('2/Boss',0)==a['lanes'].get(W+'/2/Boss/det',0)
    z=runner.observer.ask(dict(seed=q['seed'],prefix=prefix,tape=w['tape'],paths={str(i):paths(v) for i,v in logs.items()}))
    trimmed=0
    if t['stage']=='pilot':assert sig(z)==frozen[t['unit']]
    else:
        before=x['trace']['first'];clean=z['first'];trimmed=len(before)-len(clean)
        if trimmed:
            assert t['arm']=='natural' and trimmed>0 and before[trimmed:]==clean
            x['trace']['first']=clean
        assert z==x['trace'],t['unit']
    assert z['root']==pre and z['end']==w['ov_end'] and z['death']!=v['win']
    assert [[i,r['raw'],r['name']] for i,r in enumerate(z['rows'])]==v['actions']
    assert [[i,b] for i,r in enumerate(z['rows']) for b in r['cs']]==v['cs']
    assert all(r['events'].count('C')==len(r['cs']) for r in z['rows'])
    assert all(not b.get('terminal') for i,b in v['cs'])
    return dict(id=t['unit'],status='FULL',full=1,nested=len(req),cs=len(v['cs']),cpu=(runner.meter()-cpu)/1e9,
          trimmed=trimmed,opening=z['first'],trace=sig(z),outer=sig(expected),inner=sig(old),tape=sig(w['tape']))
def batch(v):
    phase,i,payload=v
    safe(True)
    dest=Z/phase/'checks'/f'{i:04}.json.gz'
    if dest.exists():
        data=obj(dest);assert data['refs']==payload and data['source']==sha(Path(__file__))
        return pin(dest)
    return put(dest,dict(refs=payload,source=sha(Path(__file__)),rows=[check(p) for p in payload]))
def run(phase):
    safe(True);p=Z/'effective.json' if phase=='main' else Z/phase/'worlds.json';worlds=read(p)
    refs=worlds['refs'];start=time.perf_counter();agg=Counter();parts=[];ids=set()
    workers=3 if phase=='pilot' else 5
    with ProcessPoolExecutor(workers,initializer=setup,initargs=(phase,)) as pool:
        for k,item in enumerate(pool.map(batch,[(phase,i//24,refs[i:i+24]) for i in range(0,len(refs),24)])):
            parts.append(item)
            for row in load(item)['rows']:
                assert row['id'] not in ids;ids.add(row['id'])
                agg.update({t:row[t] for t in ('full','nested','cs','cpu')})
            if k%24==0:print(k,agg,round(time.perf_counter()-start,2),flush=True)
    assert len(ids)==len(refs) and agg['full']==(worlds['full'] if phase=='main' else worlds['counts']['FULL'])
    print(agg,put(Z/phase/'verified.json',dict(parts=parts,worlds=pin(p),stats=agg,wall=time.perf_counter()-start)))
if __name__=='__main__':run(sys.argv[1])
