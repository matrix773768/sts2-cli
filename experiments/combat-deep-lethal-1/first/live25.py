"""Run a policy from entry, exposing a single new public decision at each step.
A second FULL pass verifies the physical tape and boundaries. It is not timed as search.
"""
from context25 import *
from propose25 import plan,rev
def next_root(b,tape):
    live=lab.live;nv=live.nv;engine=nv.LAB
    cfg=dict(eng.P,ncut=True,nshare=True,tx_force=tape,nticks=True)
    live.paired.select(live.W);engine.co=eng.poidentity.hard(cfg,live.TAG)
    engine.extract={};engine.arm='L';engine.od_inputs=[];engine.od_cost=0
    q=nd.job0(b['seed'],b['prefix'],b['expected'],b['act'])
    q.pop('prefix',None); lab.pc=cfg
    w,r=engine.run(q,'B2-NBC')
    assert w['tape']==tape and not r['invalid']
    eng.poidentity.check(w,cfg)
    if w['status']!='NightRoot':
        assert not w['search_log']and w['status']in ('Death','BattleVictory','Boss1Clear','Boss2Clear','Truncated')
        return None,engine.policy_ns
    z,=w['search_log']
    assert z['step']==len(tape) and z['submission']['public']['step']==len(tape)
    return orjson.loads(lab.encode(z)),engine.policy_ns
def run_policy(b,arm,param):
    if arm in ('P','W'):
        cfg=eng.P if arm=='P'else width()
        a=battle(b,dict(cfg,nshare=True,nframes=True))
        events=[];frames={v['step']:v for v in a['world']['night']}
        for z in a['world']['search_log']:
            j=z['step'];pub=frames[j];reason,_=rev.gate(pub,z)
            events.append(dict(j=j,reason=reason,seq=nd.path(z,a['world'])))
        return dict(raw=a,events=events,cpu=a['policy_ns'],wall=a['wall'])
    from accept25 import followup
    tape=[];events=[];stop=None
    wall=clock();cpu=dr.cpu()
    while True:
        z,ns=next_root(b,tape)
        if z is None:break
        pub=z['submission']['public'];turn=pub['board']['round']
        reason,target=rev.gate(pub,z)
        seq=commitment(z);detail=None
        if stop is not None and turn>=stop:
            action=followup(pub,z)if turn==stop and sum(e['hp']>0 for e in pub['board']['enemies'])==1 else None
            stop=None
            if action:seq=action;reason='protected_win'
        if reason=='eligible' and stop is None:
            detail=plan(b,dict(force=list(tape),pub=pub),param,False,arm,(z,dict(cpu=ns,steps=z['stats']['steps'],actor=0,n=z['count'])))
            seq=detail['arms'][arm]['seq']
            stop=turn+1
        elif reason=='eligible':reason='already_planned'
        assert seq and seq[0]!=pub['masked'] and seq[0]<len(pub['legal'])
        events.append(dict(j=len(tape),reason=reason,seq=seq,parent=z,detail=detail))
        tape.extend(seq)
    cpu=dr.cpu()-cpu;wall=clock()-wall
    a=battle(b,dict(eng.P,tx_force=tape,nframes=True,nshare=True));w=a['world']
    assert w['tape']==tape and not w['search_log']
    obs={p['step']:p for p in w['night']}
    assert all(obs[q['j']]==q['parent']['submission']['public'] for q in events)
    return dict(raw=a,events=events,cpu=cpu,wall=wall)
def init(path,slots):
    global folder,spec0
    folder=path;spec0=read(path/'start.json');initialize(path,slots)
def process(job):
    m,x,rows=job;source=xp.getdata(x);out=[]
    for i,r in rows:
        ensure();b=bound(r,source,x)
        items={}
        for arm in sorted(spec0['arms'],key=lambda a:sig(['battle25',r['entry_key'],a])):
            items[arm]=run_policy(b,arm,spec0['param'])
        out.append([i,dict(r=r,prior_loss=not b['expected']['win'],items=items)])
    return publish(folder,job,out)
def run(tag,build,n,workers):
    dev=tag.startswith('dev')
    if dev:
        from propose25 import DEFAULT
        param=DEFAULT
        rows=read(DL/'dev.gz')
        rows=[next(r for r in rows if cell(r)==c)for c in sorted(set(map(cell,rows)))]
    else:
        protocol=read(DL/'lock.json');outcome=read(DL/'decision.json')
        assert int(n)==outcome['battles'] and build==protocol['build']
        param=protocol['param']
        rows=read(DL/'whole.gz')[:int(n)]
    cfg=spec(tag,build,dict(dev=dev,count=len(rows),hash=sig(rows),arms=['P','W','Eval','Plan'],param=param))
    launch(cfg,process,jobs_for(rows),int(workers),init)
    print('fixed',len(rows),elapsed_store(cfg))
if __name__=='__main__':run(*sys.argv[1:])
