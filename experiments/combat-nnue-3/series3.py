"""Fresh DEV arms, balanced order and common legal condition streams."""
from data3 import *
from contextlib import ExitStack
from statistics import mean
STUDENTS=[a+g+s for s in 'abc' for g in '23' for a in 'FG']
MAIN=['mu','G1',*STUDENTS]
SEARCH=['T','TG','fast']
DRINK={82,84,85,86,87,92,94,95,96,97,118,119}
def actions(b):
    return [a for v in b['steps'] for a in v[3].to_bytes(v[4],'little')]
def drinks(b):return sum(a in DRINK for a in actions(b))
def arms(group):return SEARCH if group=='H' else MAIN
def which(a):return a if a in STUDENTS else 'G1'
def mode(a):return 'TG' if a=='fast' else (a if a in ['mu','T','TG'] else 'G')
def sel(group,cfg):
    by={r['rank']:r for r in get('pool.gz')['rows']}
    return [by[i] for i in cfg[group]]
def lock():
    guard()
    cfg=design()
    assert all(pin(HOME/k)==h for k,h in cfg['files'].items())
    assert pin(DOC/'DESIGN.md')==cfg['design'] and pin(DOC/'ROSTER.csv')==cfg['roster']
    weights={a:verify_weight(a) for a in ['G1']+STUDENTS}
    assert len(set(weights.values()))==13
    assert get('cold/lineage.json')['pairs']==6
    manifest=dict(binary=cfg['binary'],design=pin(OUT/'design.json'),names=MAIN,weights=weights,
       field=SEARCH,nominee='G3a',native=cfg['native'],created=time.time(),source=pin(HOME/'series3.py'),
       driver=pin(HOME/'physical3.py'),diagnostic=pin(HOME/'disagree3.py'))
    print('lock',save('lock.json',manifest))
def valid():
    cfg=design()
    plan=get('lock.json')
    assert plan['design']==pin(OUT/'design.json') and plan['source']==pin(HOME/'series3.py')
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
                salt=number('outer3',r['key'],i)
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
def speed():
    cfg=valid()
    panel={r['rank']:r for r in get('pilot/plan.gz')['rows']}
    cases=get('pilot/prices.gz')
    rows=[]
    names=['G1',*STUDENTS]
    with ExitStack() as stack:
        hosts={a:stack.enter_context(service(BUILD,a)) for a in names}
        for a,h in hosts.items():
            send(h,'bench',panel['228'],*panel['228']['state'],25)
        for i,c in enumerate(cases):
            j=i%len(names)
            for a in names[j:]+names[:j]:
                data=send(hosts[a],'bench',panel[c['rank']],*c['state'],500)
                ns,count,forward,m,checksum=data['P'][0]
                assert m==len(c['menu'])
                rows.append(dict(case=i,arm=a,ns=ns,forward=forward,calls=count,width=m,total=checksum,loops=500))
    table('BENCH.csv',rows)
    print('same menus',len(cases),len(names))
if __name__=='__main__':
    for a in sys.argv[1:]:
        if a=='lock':lock()
        elif a=='speed':speed()
        else:run(a)
