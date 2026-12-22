"""Standalone environment keeper. Success receipt contains no answers, items, or sampled keys."""
from lab import *
import secrets
from make_data import make,roots,key,tags,phase,Question,identity
from api import *
FILES='EVAL-LOCK.md api.py lesson.py cpu.py splits.py make_data.py contract_test.py lab.py flat.py bench.py lock.py base.json visible.json contract-tests.json bench.json'.split()
def lock():
    assert not Path('plan.json').exists() and protected()==js('base.json')['base']
    setup=dict(seeds=[85009,85021,85037,85049,85061,85079,85087],updates=[2048,4096,6144],steps=[2048,2304,6144,6528,12288],budget=[WIDTH,LIMIT,MAX_WORK],threshold=.90,shots=[0,1,4,16,64,256],args=[160,192,128,256],files={f:fh(f) for f in FILES})
    target=D/'vault'
    seed_file=target/'random.key'
    if not seed_file.exists():put(seed_file,secrets.token_bytes(24))
    seed=int.from_bytes(seed_file.read_bytes(),'little')
    v=make(True,seed,*setup['args'])
    old=unpack(D/'visible/training.gz')
    seen={key(Question(*q))for _,q,*x in old}
    held=set()
    for name,group in v['panel'].items():
        for q,w,y in group:
            if name.endswith('seen'):assert key(q) in seen
            else:
                h,t=tags(q)
                assert h and not t and not key(q) in seen
                assert (phase(q)==0)==name.startswith('early')
                held.add(key(q))
    for g in v['pairs'].values():
        for items,k in g:
            assert len({q for q,w,y in items})==1
            for q,w,y in items:assert tags(q)[0] and not tags(q)[1] and key(q)not in seen
            for a,b in ((0,1),(2,3)):
                assert items[a][1][:3]==items[b][1][:3] and (items[a][2]!=items[b][2])==(a==0)
    for j,g in v['adapt'].items():
        s={key(q) for q,w,y in g['support']}
        for role,items in g.items():
            for q,w,y in items:
                assert not any(tags(q)) and int(j) in q[:3] and key(q) not in seen and key(q) not in held and (key(q) in s)==(role=='support')
    ids=list(roots(v))
    assert len(set(ids))==len(ids) and not set(ids).intersection(unpack(D/'visible/roots.gz'))
    b=put(target/'data.gz',v)
    setup.update(vault=dict(data=b,key=fh(seed_file),root_digest=sha(raw(sorted(ids))),overlap=0,core_cells=sum(not k.endswith('seen')for k in v['panel']),verified=True))
    a=put('plan.json',setup)
    put('plan.sha256',a+'  plan.json\n')
    state('sealed environment','Flat + up to two learners','train on visible only',26100)
    print(a,setup['vault'])
if __name__=='__main__':
    with job('lock'):
        try:lock()
        except Exception as e:
            print('NOT LOCKED',type(e).__name__,e.__traceback__.tb_next.tb_lineno)
            sys.exit(2)
