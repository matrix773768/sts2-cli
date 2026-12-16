"""Check independent proof, endpoint state, actor replay and nested samples again, in a fresh process."""
from domain6 import *
from rp_assay6 import (BOSSES,put5,checked,binding,query,endpoint,result_check,DES,
    READY,ProcessPoolExecutor)
from rp_batch6 import identity,path,PHASE
from collections import Counter
from functools import lru_cache

get=lru_cache(maxsize=40)(checked)
AUDIT=JOB/'audit'
GROUPS=dict(training=['two','paired','repeat','interaction'],selection=['discover','challenge'],
            held=['confirm'])

def verify(item):
    seed,seq,tag,rec=item
    u=get(seed)
    r=read(open_pin(rec))
    o=read(open_pin(r['payload']))
    n=r['spec']['n']
    assert identity(u,seq,tag,n)==o['spec']==r['spec']
    state=endpoint(u,seq)
    counts=Counter()
    for x,y,k in zip(o['samples'],r['labels'],o['spec']['keys'],strict=True):
        p=x['proof']
        assert y==x['label'] and y['picks']==seq and y['tag']==tag and y['before']==sig(state)
        q,a=query(u,seq,y['enemy'],y['k'],tag)
        assert p['query']==q and k==[y['enemy'],y['k'],str(q['key']),a]
        assert str(q['key'])==y['key'] and a==y['actor'] and y['seed']==seed==p['seed']
        binding(u,seq,p['entry'],q)
        z,diag=result_check(p,x['offers'],a,state)
        # Native progress returns tuples. Compare their exact serialized JSON values.
        assert {k:y[k] for k in z}==orjson.loads(orjson.dumps(z)) and diag==y['profile']
        assert sig(p['actions'])==y['trace'] and y['win']==p['fight']['win']==y['won']
        assert y['paid']==(p['fight']['hp'] if y['win'] else 0)
        counts.update(fights=1,wins=y['win'],actions=y['actions'],b=diag.get('b_verified',0),
            c=diag.get('c_verified',0),transitions=diag.get('transitions',0))
    return dict(seed=seed,seq=seq,tag=tag,receipt=rec,payload=r['payload'],counts=counts)

def main(group,workers):
    assert group in GROUPS
    plan=[]
    for tag in GROUPS[group]:
        if tag=='discover':
            for src in sorted((JOB/'search/meter').glob('*/*.json')):
                s=int(src.parent.name)
                seq=list(map(int,src.stem))
                rec=read(src)['receipt']
                assert open_pin(rec)==path(s,seq,tag).with_suffix('.receipt')
                plan.append([s,seq,tag,rec])
        else:
            reg=read(PHASE/(tag+'.json.gz'))
            for (s,q,t,n),rec in zip(reg['tasks'],reg['receipts'],strict=True):
                assert t==tag and open_pin(rec)==path(s,q,tag).with_suffix('.receipt')
                plan.append([s,q,t,rec])
        assert len([x for x in plan if x[2]==tag])==len(list((JOB/'samples'/tag).glob('*/*.receipt')))
    records=[]
    total=Counter()
    print(group,len(plan),flush=True)
    with ProcessPoolExecutor(workers) as pool:
        for i,v in enumerate(pool.map(verify,plan,chunksize=3),1):
            records.append(v)
            total.update(v['counts'])
            if i%100==0:
                gate(100000000)
                print(i,total,flush=True)
    print(total,put5(AUDIT/(group+'.json.gz'),dict(group=group,records=records,total=total,backend=read(READY)['backend'])))

if __name__=='__main__':
    main(sys.argv[1],int(sys.argv[2]))
