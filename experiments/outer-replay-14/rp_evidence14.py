"""Read-only receipt ledger audit. No simulation or game backend is opened."""
from base14 import *
from rp_seal12 import entries
from collections import Counter
import gc
def audit():
    safe()
    fixed()
    gc.disable()
    for k,v in read(LAST/'manifest.json').items():assert sha(LAST/k)==v
    assert read(LAST/'identity.json')['scores']==sha(HIST13/'model/predictions.json.gz')
    new,dev,seen={},set(),set()
    for z in fast(ORDER)['items']+fast(ORDER)['dev']:
        q=z['q']
        assert q['id'] not in new
        new[q['id']]=z
        if z['source']=='dev':dev.add(q['seed'])
        else:seen.add(q['seed'])
    confirm=[{x['seed'] for x in s} for s in fast(LAST/'roots.json.gz').values()]
    assert not confirm[0]&confirm[1] and not seen&dev and not (dev|seen)&set.union(*confirm)
    stats=[]
    for root,phases in [(HIST13,['K1','A','B','TA','TB']),(OLD,['K1','dev'])]:
        ix=root/'inventory.json.gz'
        assert sha(ix)==read(root/'closed.json')['inventory']
        inv=fast(ix)
        def checkref(ref):
            p=ASSET/ref['path']
            name=p.relative_to(root).as_posix()
            assert inv[name]==[ref['bytes'],ref['sha256']]
            return p
        for phase in phases:
            safe()
            batch=root/f'batches/{phase}.json.gz'
            sec=root/f'second/{phase}.json.gz'
            b=fast(batch);s=fast(sec)
            assert b['complete'] and s['source']==pin(batch)
            assert sha(batch)==inv[batch.relative_to(root).as_posix()][1] and sha(sec)==inv[sec.relative_to(root).as_posix()][1]
            assert b['lock']==pin(checkref(b['lock']))
            design=fast(checkref(b['lock']))
            assert design['policy']==POLHASH
            count=0;used=0;bits=Counter()
            for t,h,a,r in zip(design['tasks'],b['refs'],b['audit'],s['results'],strict=True):
                source=phase in ['K1','dev']
                if root==OLD and t['id'] not in new:continue
                p=checkref(h)
                if used%1200==0:safe();gc.collect()
                assert sha(p)==h['sha256'] and sig(t)==a['task']
                z=fast(p)
                assert z['t']==t and r[0] and t['arms']=='N'
                proof=checkref(z['payload'])
                assert proof.stat().st_size==z['payload']['bytes']
                if root==OLD:assert sha(proof)==z['payload']['sha256']
                y=[]
                for v,u in zip(z['rows'],r[0],strict=True):
                    assert v['net']==v['cap']-(v['end'] if v['won'] else 0)
                    assert u==[v['net'],1-v['won']]
                    y.append(v['net'])
                if source:
                    e=new.pop(t['id'])
                    assert h==e['receipt'] and e['task']==sig(t) and e['y']==y
                    assert e['q']['enemy']==t['enemy'] and e['q']['seed']==t['seed']
                    assert len(y)==(16 if phase=='dev' else 4)
                used+=1;count+=len(y);bits.update(B=r[1],C=r[2])
            assert count==dict(K1=47984,dev=6400,A=3744,B=3744,TA=11776,TB=11776)[phase]
            stats.append(dict(source=root.parent.name,phase=phase,receipts=used,records=count,batch=sha(batch),second=sha(sec),**bits))
            print(root.parent.name,phase,count,flush=True)
        if root==HIST13:
            assert entries(root,['closed.json','inventory.json.gz'])==inv
            print('entire RP13B inventory',len(inv),flush=True)
        del inv
        gc.collect()
    assert not new
    table('receipts.csv',stats)
    emit('evidence.json',dict(worlds=len(seen),development=len(dev),historical=sorted(map(len,confirm)),
        inventory=sha(HIST13/'inventory.json.gz'),manifest=sha(LAST/'manifest.json'),previous=PREVHASH,
        old=sha(OLD/'closed.json'),old_inventory=sha(OLD/'inventory.json.gz'),policy=sha(POLICY),
        reference={p.name:sha(p) for p in (HOME/'reference').iterdir()},history=sha(HOME/'historical-replay.txt')))
if __name__=='__main__':audit()
