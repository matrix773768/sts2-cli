"""Re-submit the complete P0 and transfer tapes to the official independent proof engines."""
from service1 import *
import arena
from act2_proof import verify
def cold(item):
    kind,s,ref=item;bundle=load(ref);ok=[]
    if bundle['status']!='ok':return dict(kind=kind,seed=s,error=ref)
    pack={'P0':bundle['record']['data']} if kind=='donor' else bundle['arms']
    for name,a in pack.items():
        assert valid(a,name) and a['seed']==s
        result=a['result'];world=a['world']
        assert list(a['variant'])==list(arena.nv.LEGACY)
        todo=[];bad=Counter()
        for k in ('b','c'):
            for offer in result[k+'_receipts']:
                for sub in offer['samples']:
                    if sub.get('failure'):
                        assert not sub['verified'];bad[sub['failure']]+=1
                    else:
                        assert sub.pop('verified')
                        saved=sub.pop('proof')
                        todo.append((sub,saved))
        receipt=verify(arena.nv.LAB,s,world,result,a['variant'][1],lambda k,q:True,act2=True)
        for k in ['actual','outside','counts','boundary']:assert receipt[k]==a['proof'][k]
        assert all(row['verified'] and row['proof']==proof for row,proof in todo)
        counts=receipt['counts'];assert sum(counts.get(k+'_passed',0) for k in ('b','c'))==len(todo)
        ok.append(dict(name=name,proofs=len(todo),counts=counts,fallbacks=bad,battles=len(world['settled'])))
    return dict(kind=kind,seed=s,ok=ok,raw=ref)
def main(phase):
    safe();p=Z/phase;tasks=[]
    for name in ('donor','natural'):
        parents=obj(p/(name+'.json.gz'))['parents']
        for s,ref,*_ in (parents if phase=='main' else parents[:2]):
            tasks.append((name,s,ref))
    out,perf=runpool(tasks,cold,setup,({},),workers=4 if phase=='main' else 2,batch=32,late=True)
    counts=Counter();errors=Counter()
    for r in out:
        for v in r.get('ok',[]):
            counts.update({r['kind']:1,r['kind']+'_proofs':v['proofs'],r['kind']+'_battles':v['battles']})
            errors.update(v['fallbacks'])
    print(counts,errors,flush=True)
    if phase=='main':
        ref=stable(p/'replay.json.gz',dict(rows=out,**perf))
        emit('full.json',dict(verified=counts,unsubmitted=errors,readout=ref,wall=perf['wall']))
if __name__=='__main__':main(sys.argv[1])
