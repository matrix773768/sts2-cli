"""Fresh DEV arms, balanced order and common legal condition streams."""
from design4 import *
from contextlib import ExitStack
from statistics import mean
NETWORKS=ARMS[3:]
MAIN=ARMS
SEARCH=['T','TG']
DRINK={82,84,85,86,87,92,94,95,96,97,118,119}
def actions(b):
    return [a for v in b['steps'] for a in v[3].to_bytes(v[4],'little')]
def drinks(b):return sum(a in DRINK for a in actions(b))
def arms(group):return SEARCH if group=='H' else MAIN
def which(a):return a if a in MAIN[1:] else 'G1'
def mode(a):return a if a in ['mu','T','TG'] else 'G'
def sel(group,cfg):
    by={r['rank']:r for r in get('pool.gz')['rows']}
    return [by[i] for i in cfg[group]]
def lock():
    guard()
    cfg=design()
    weights={a:verify_weight(a) for a in MAIN[1:]}
    assert len(set(weights.values()))==32 and all(which(a)==a and mode(a)=='G' for a in MAIN[1:])
    for k in NETWORKS:
        m=get(k+'/model.json')
        assert m['code']==pin(HOME/'learn4.py') and m['design']==pin(OUT/'design.json')
    assert get('review/training.json')['chains']==3
    spec=dict(binary=cfg['binary'],design=pin(OUT/'design.json'),names=MAIN,weights=weights,field=SEARCH,nominee=cfg['nominee'],
              native=cfg['native'],created=time.time(),source=pin(HOME/'series4.py'),driver=pin(HOME/'physical4.py'),
              scripts={x:pin(HOME/x) for x in ('stats4.py','review4.py','learn4.py','validation4.py')})
    print('lock',save('lock.json',spec))
def valid():
    cfg=design()
    plan=get('lock.json')
    assert plan['design']==pin(OUT/'design.json') and plan['source']==pin(HOME/'series4.py')
    assert plan['binary']==pin(executable(BUILD)) and plan['names']==MAIN and plan['field']==SEARCH
    assert all(verify_weight(k)==h for k,h in plan['weights'].items())
    return cfg
def run(group):
    cfg=valid()
    guard()
    d=OUT/group
    d.mkdir(exist_ok=True)
    roster=sel(group,cfg)
    models=arms(group)
    tails=cfg['subtails' if group=='H' else 'tails']
    save(d/'plan.json',dict(lock=pin(OUT/'lock.json'),arms=models,ids=cfg[group],tails=tails))
    with ExitStack() as stack:
        warm=history('dev.gz')['groups']['S'][0]
        services={name:stack.enter_context(service(BUILD,name)) for name in sorted(set(map(which,models)))}
        for a in models:
            battle(services[which(a)],warm,mode(a),12,cfg['rollouts'].get(a,24),44331)
        for j,r in enumerate(roster):
            rank=r['rank']
            q=d/(rank+'.gz')
            if q.exists():continue
            guard()
            obj=[]
            for i in range(tails):
                order=(i+j)%len(models)
                salt=number('outer4',r['key'],i)
                replies={}
                for a in models[order:]+models[:order]:
                    b=battle(services[which(a)],r,mode(a),12,cfg['rollouts'].get(a,24),salt)
                    if a not in SEARCH:assert all(not unpack(v)['trials'] and not unpack(v)['cuts'] for v in b['steps'])
                    replies[a]=b
                obj.append(replies)
            save(q,dict(rank=rank,key=r['key'],rolls=obj))
            if j%8==0:print(group,j,len(roster),flush=True)
def load(group,r):
    src='L' if group=='H' else group
    q=get(src+'/'+r['rank']+'.gz')
    assert r['key']==q['key'] and r['rank']==q['rank']
    if group=='H':
        f=get('H/'+r['rank']+'.gz')
        assert q['key']==f['key']
        return [dict(v,**u) for v,u in zip(q['rolls'],f['rolls'])]
    return q['rolls']
if __name__=='__main__':
    for a in sys.argv[1:]:
        if a=='lock':lock()
        else:run(a)
