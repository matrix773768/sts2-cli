"""Prespecified one-decision follow-up. Run in its own process, same measured driver."""
import sys
import battle9 as b
import audit9 as a
from common9 import *
from collections import defaultdict, Counter

ARMS='PrTVN'
def version(arm,stage):
    return 'T' if arm=='V' and stage>0 else arm

def choose(host):
    base=b.method_original(host)
    def one(g,s,u,arm,index):
        return base(g,s,u,version(arm,index),index)
    return one

def sample(label):
    assert label in ('stress','extra')
    earlier=load('test/lock.json')['sample'][1:]
    if label=='stress':
        # Fixed positions of all clock repeats in the original timed experiment.
        # A later machine may trigger different repeats. Never feed timing into a policy.
        return [earlier[i-1]['rank'] for i in (14,19,95)]
    donors={v['donor']for v in earlier}
    donors.update(v['donor']for v in csvread(D/'FINAL-CERT.csv'))
    assert len(donors)==219
    assert hashfile(D/'SCOPE.csv')==read(D/'DOMAIN.json')['data']
    admitted={v['rank'] for v in csvread(D/'SCOPE.csv') if v['menu']=='1'}-{'5786','24978','24986'}
    items=defaultdict(list)
    for r in b.authorized():
        if r['rank'] in admitted:
            items[r['room'],r['enc']].append(r)
    out=[]
    for j in range(2):
        for (room,enemy),cell in sorted(items.items()):
            if j and room=='Weak':continue
            rest=[r for r in cell if sha(r['donor'].encode())[:16] not in donors]
            if not rest:continue
            item=min(rest,key=lambda r:sha(raw(['S9-one-decision',j,key(r)])))
            donors.add(sha(item['donor'].encode())[:16])
            out.append(item['rank'])
    return out

def install(label):
    # These two local hooks leave the locked driver, native adapter and policies untouched on disk.
    b.CONFIG['V']=b.CONFIG['N']
    assert a.CONFIG is b.CONFIG
    selected=sample(label)
    def field(group):
        assert group=='transfer'
        return selected
    b.roster=a.roster=field
    b.method_original=b.method
    b.method=choose
    return selected

def ledger(label,ids):
    return dict(label=label,arms=ARMS,first={a:b.CONFIG[a]for a in 'TVN'},
        following={a:b.CONFIG[version(a,1)]for a in 'TVN'},ranks=ids,
        budget='No changes. First decision of V uses N, subsequent decisions use T.',
        protocol=hashfile(DOC/'FOLLOWUP.md'),driver=hashfile(HERE/'once9.py'),
        old=hashfile(OUT/'test/lock.json'),engine=hashfile(EXE))

def run(mode,label):
    ids=install(label)
    meta=ledger(label,ids)
    if mode=='lock':
        store(label+'/one.json',meta)
        b.pin(label,'transfer',ARMS)
        print(label,len(ids))
        return
    assert load(label+'/one.json')==meta
    assert [v['rank']for v in load(label+'/lock.json')['sample'][1:]]==ids
    if mode=='play':b.paired(label,'transfer',ARMS)
    elif mode=='audit':
        a.audit_batch(label,resolve=version)
    else:raise ValueError(mode)

if __name__=='__main__':
    run(*sys.argv[1:])
