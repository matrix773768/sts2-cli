from make_data import *
from api import *
from cpu import run
def check_contract():
    w=[3,2,1,1,[[1]*18,[2]*18,[3]*18]]
    op=lambda s:tuple(CODE[x]for x in s.split())
    assert run(op('u0 hits * MAX STOP'),w).answer==9
    assert run(op('u0 hits * cost energy le KEEP MAX STOP'),w).answer==4
    assert run(op('u0 SET cost SET energy le KEEP MAX STOP'),w).answer==2
    assert run(op('u0 u1 - MAX STOP'),w).answer==0
    assert run(op('u0 u1 energy le u1 energy ge * KEEP MIN STOP'),w).answer==2
    assert run(op('u0 u1 strength - target ge KEEP SUM STOP'),w).answer==EMPTY
    assert run(op('LOOK u0 MIN STOP'),w).looked==1
    for p in ['STOP','u0 STOP','u1 MAX MAX STOP','u1 u2 KEEP SUM STOP','u1 LOOK MAX STOP','u0 SUM','u0 u0 MAX STOP','u1 SET u2 + MIN STOP','u0 SET SET SUM STOP',' '.join(['u0']*13),' '.join(['u0']+['u0 +']*21+['MAX STOP'])]:
        assert run(op(p),w).status>0,p
    assert run(op('u0 MAX STOP'),w,block='u0').status==5
    assert run([200],w).status==3
    assert run(op('u1')+op('COPY *')*6+op('MAX STOP'),w).status==7
    verify=js('visible.json')
    for k,h in verify['files'].items():assert fh(D/('visible/'+k+'.gz'))==h
    train=unpack(D/'visible/training.gz')
    seen=set();symbols=set()
    for j,q,w,y,c in train:
        q=Question(*q)
        assert grade(q,w)==y and c==list(expert(q,w[3])) and not any(tags(q))
        symbols.update(c);seen.add(key(q))
    assert symbols==set(range(NUM))-{CODE['spare']}
    dev=unpack(D/'visible/development.gz')
    for name,v in dev['panel'].items():
        for q,w,y in v:
            q=Question(*q)
            assert grade(q,w)==y
            assert not tags(q)[0]
            assert (key(q) in seen)==name.endswith('seen')
    for group in dev['adapt'].values():
        for v in group.values():
            for q,w,y in v:
                assert not any(tags(Question(*q))) and grade(Question(*q),w)==y
    for v in dev['pairs'].values():
        for pairs,k in v:
            for x in (0,2):
                a,b=pairs[x:x+2]
                assert a[0]==b[0] and a[1][:3]==b[1][:3] and (a[2]==b[2])==(x==2)
                for q,w,y in (a,b):
                    assert not tags(Question(*q))[0] and grade(Question(*q),w)==y
    allq=list(space())
    detail=dict(semantic_domain=len(allq),unique_training=len(seen),train=len(train),dev=verify['development_rows'],max_actions=max(len(expert(q,1))for q in allq),max_calls=max(sum(0<a<=1+len(FIELDS)for a in expert(q,1))for q in allq),min_calls=min(sum(0<a<=1+len(FIELDS)for a in expert(q,0))for q in allq))
    assert len(allq)==len(set(map(key,allq))) and detail['max_actions']<=WIDTH and detail['max_calls']<=LIMIT
    print(detail);put('contract-tests.json',detail)
if __name__=='__main__':
    with job('tests'):check_contract()
