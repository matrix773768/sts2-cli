"""Blind confirmation from new starts, with no training worker or intervention hook."""
from service1 import *
import arena,paired
def roster(src,names,n):
    rows=[]
    for g in TIERS:
        pool=[]
        for s,ref,options,ok in src['parents']:
            eligible=[q for q in options if q[1]==g]
            if not eligible:continue
            assert ok
            j,_,start,enc=min(eligible,key=lambda z:key('confirm',g,s,z[2]))
            pool.append(dict(seed=s,parent=ref,j=j,start=start,room=g,enc=enc,order=sorted(names,key=lambda name:key('order',g,s,name))))
        rows.append(sorted(pool,key=lambda r:key('confirm',g,r['seed'])))
    take=min(n,*map(len,rows))
    assert take>0
    return sorted(rows[0][:take]+rows[1][:take],key=lambda q:key('dispatch',q['room'],q['seed']))
def lock(phase,models):
    p=Z/phase;pilot=phase=='pilot';src=p/'donor.json.gz';allrows=obj(src)
    assert [x[0] for x in allrows['parents']]==registry()['roles']['pilot' if pilot else 'confirm'][:allrows['n']]
    n=12 if pilot else locked()['rooms']
    seq=roster(allrows,models,n)
    ref=stable(p/'test-order.json.gz',seq)
    info=dict(frozen=pin(p/'frozen.json'),donors=pin(src),slate=ref,count=len(seq),target=n,models=models,proof=pin(REG))
    stable(p/'test.json',info)
    return seq
def battle(arg):
    phase,item,repeat=arg
    safe(repeat)
    name=arena.unique(item)
    dest=Z/phase/('reverse' if repeat else 'arena')/(name+'.json.gz')
    if dest.exists():
        x=obj(dest);assert x['item']==item;return pin(dest)
    q=arena.load_entry(item);out={};fail={};base=None
    order=item['order'][::-1] if repeat else item['order']
    for n in order:
        try:
            a=arena.battle(q,n)
            root=a['world']['audit_root_public']
            if base==None:base=root
            assert root==base and a['tensor']==arena.nv.LAB.ids[n]
            bad=[r for z in a['info']['b_receipts'] for r in z['samples'] if not r['verified']]
            if bad:fail[n]=[[r.get('status'),r.get('rejected_public_fields')] for r in bad]
            out[n]=a
        except Exception:
            fail[n]=traceback.format_exc()[-1200:]
            print('unresolved',name,n,fail[n][-400:],flush=True)
    assert out
    return put(dest,dict(item=item,answers=out,issues=fail,order=order))
def combo(arg):
    what,t=arg
    if what=='fight':return battle(t)
    from rp_trip1 import trip
    return trip(t)
def main(phase):
    p=Z/phase;pilot=phase=='pilot'
    if pilot and not (p/'frozen.json').exists():
        src=read(p/'trained.json')
        stable(p/'frozen.json',dict(models=src['models'],train=pin(p/'trained.json')))
    refs=models(phase)
    assert len(refs)==(3 if pilot else 10)
    seq=lock(phase,refs)
    tasks=[('fight',(phase,t,False)) for t in seq]
    if pilot:
        tasks+=[('trip',(phase,'natural',s,list(refs))) for s in registry()['roles']['demo'][:12]]
    results,timing=runpool(tasks,combo,setup,(refs,),workers=8,batch=24)
    raw=results[:len(seq)]
    if pilot:
        y=results[len(seq):];assert all(q[1]=='ok' for q in y)
        print(stable(p/'natural.json.gz',dict(parents=[[s,q[0]] for s,q in zip(registry()['roles']['demo'],y)])))
    print(put(p/'arena.json',dict(raw=raw,**timing,design=pin(p/'test.json'),size=sum(x['bytes'] for x in raw))))
if __name__=='__main__':main(sys.argv[1])
