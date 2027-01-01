"""Retrospective verification only. Send every original condition separately to
the three native proof services and primitive rule probe, without any tape cache.
No F7 actions are computed. Write only under fresh sibling review namespaces."""
from hub7 import *
import archive7 as store
RAW=R.parent/X.name
HOST=L/X.name/'run01'
def check_core():
    main=get(D/'CLOSED.json')
    for path,mark in zip((RAW,HOST),main,strict=True):
        assert mark['marker']==digest(path/'closed.json')
        assert mark['evidence']==digest(path/'evidence.sha256')
        assert mark['freeze']==digest(D/'FROZEN.json')
def footprint(z):
    if 'control'in z:
        u=z['control']
        return u['tape'],u['settled'],u['won'],u['proof']['boundary']['end']
    w=z['result']['world'];s,=w['settled']
    return w['tape'],s['hp'],s['win'],w['ov_end']
def one(v,b,tape,expect,other):
    # Deliberately pass through the binary interfaces rather than the primary
    # Verify.independent, inspect, truth7.cold or the Python policy clients.
    root=b['prefix'];start=len(root);sequence=root+tape
    job=dict(v.nv.fight_job(b['seed'],root,b['expected']),act=b['act'])
    proof,=v.lab.proof.check([dict(job,search=False,open=True,audit_root=False,paired_audit=tape)])
    lifted,=v.lab.act_proof.check([dict(seed=b['seed'],native_tape=sequence)])
    terminal,=v.lab.boundary_proof.check([dict(seed=b['seed'],act2_replay=sequence)])
    frames=v.probe(**pv.hdr(b),init=True,actions=tape)
    assert len(frames)==len(tape)+1
    assert proof['entry']==b['entry']and proof['status']=='verified'
    assert proof['hp']==expect['hp']==frames[-1]['settled']
    assert proof['win']==bool(proof['hp']>0)and proof['potions']==expect['drink']
    assert lifted['entries'][-1]==[start,b['floor'],b['enc'],b['room'],b['boss'],b['entry']]
    assert lifted['settlements'][-1]==[len(sequence)-1,proof['hp']]
    assert [a for a in lifted['actions']if a[0]>=start]==[[start+i,k]for i,k in enumerate(tape)]
    assert terminal['steps']==len(sequence)and terminal['death']!=proof['win']
    assert len(proof['actions'])==len(tape)==expect['n']
    charges=[]
    for i,k in enumerate(tape):
        assert frames[i+1]['index']==k
        assert frames[i]['detail'][k]==proof['actions'][i]
        charges.append(sum(max(0,x-y)for x,y in frames[i+1]['paid']))
    assert sum(charges)==expect['paid']
    # Consult the earlier shared proof only after building this separate one.
    anchor=get(other)
    u=anchor['native']
    assert u['tape']==tape and anchor['frames']==frames
    assert u['fees']==charges and u['proof']==dict(binding=proof,trace=lifted,boundary=terminal)
    return dict(sha=sig([proof,lifted,terminal,frames]),hp=proof['hp'],won=proof['win'],end=terminal['end'],
                acts=len(tape),drink=proof['potions'],paid=sum(charges))
def review(limit='0'):
    assert g and g.startswith('unshared')and not H.exists()and not W.exists()
    guard(True);check_core()
    first=state();assert first['left']>0
    plan=checkpins('FROZEN')
    setup()
    count=int(limit)
    orders=[('locked','arms','rounds','review'),('safety','otherArms','moreRuns','reviewExtra')]
    output=[];seen=set()
    try:
        with closing(pv.Verify())as host:
            for group,arms,labels,reference in orders:
                chain=plan[reference]
                plan_rows=get(HOST/(group+'.gz'))
                table={(r['id'],r['mode']):r for r in get(HOST/'jobs'/(chain+'_0_0.json'))['results']}
                assert len(table)==len(plan_rows)*len(plan[arms])
                if count:plan_rows=plan_rows[:count]
                for j,(r,b)in enumerate(plan_rows):
                    sample=[];k=r['id']
                    assert state()['left']>0
                    assert bdata(r)==b
                    for actor in reversed(plan[arms]):
                        guard()
                        assert (group,actor,k)not in seen
                        seen.add((group,actor,k))
                        exp=table[k,actor]
                        # Use the order opposite to the first pass as the replay source.
                        left,right=[get(RAW/d/actor/(k+'.gz'))for d in plan[labels]]
                        assert left['case']==right['case']==r and left['b']==right['b']==b
                        assert left['mode']==right['mode']==actor
                        assert not left.get('offline')and not right.get('offline')
                        t,h,w,end=footprint(right);assert footprint(left)==(t,h,w,end)
                        when=tick()
                        verified=one(host,b,t,exp,RAW/chain/exp['proof']/(k+'.gz'))
                        cost=tick()-when
                        assert (h,w,end)==(verified['hp'],verified['won'],verified.pop('end'))
                        row=dict(group=group,actor=actor,id=k,ns=cost,**verified)
                        output.append(row);sample.append(row)
                    log(W/group/(k+'.gz'),dict(at=state(),rows=sample))
                    if not j%20:print(group,j,len(output),round(state()['elapsed']-first['elapsed'],2),flush=True)
            procs=host.c.lab.proc_events
    except BaseException as exc:
        log(H/'problem.json',dict(at=state(),after=len(output),error=type(exc).__name__,cause=str(exc)[:256]))
        raise
    summary=dict(end=state(),start=first,n=len(output),steps=sum(v['acts']for v in output),passed=sig(output),
        freeze=digest(D/'FROZEN.json'),code=digest(X/'unshared7.py'),procs=procs,pilot=count)
    log(H/'run.json',summary)
    print(summary['n'],summary['steps'],summary['end']['elapsed']-first['elapsed'],flush=True)
def seal():
    assert g and g.startswith('unshared')
    run=get(H/'run.json')
    for folder in (W,H):
        items=store.contents(folder)
        idx=store.hashblock(folder,[p for p,n in items])
        store.put(folder/'evidence.sha256',idx)
        store.record(folder/'closed.json',dict(n=run['n'],bytes=sum(n for p,n in items),records=len(items),
           source=digest(H/'run.json'),checksum=digest(folder/'evidence.sha256')))
def examine(*areas):
    assert not g and areas
    check_core()
    meta=[];files=[X/'unshared7.py']
    for name in areas:
        assert name.startswith('unshared')and name.isidentifier()
        base=H.parent/name;folder=W.parent/(W.name+'-'+name)
        run=get(base/'run.json')
        assert run['code']==digest(X/'unshared7.py')and run['freeze']==digest(D/'FROZEN.json')
        for root in (folder,base):
            items=store.contents(root)
            mark=get(root/'closed.json')
            files.extend(root/k for k in ('closed.json','evidence.sha256'))
            assert mark['bytes']==sum(n for p,n in items)and mark['records']==len(items)
            assert mark['source']==digest(base/'run.json')and mark['checksum']==digest(root/'evidence.sha256')
            assert store.hashblock(root,[p for p,n in items])==(root/'evidence.sha256').read_bytes()
        result=[];summaries={};p=get(D/'FROZEN.json')['plan']
        for group,arms,stem in [('locked','arms','FIGHT_'),('safety','otherArms','REPEAT_')]:
            inputs={a:{r['id']:r for r in read(stem+a)}for a in p[arms]}
            observed=Counter()
            batch=get(H/(group+'.gz'))
            for r,b in batch[:run['pilot']or len(batch)]:
                record=get(folder/group/(r['id']+'.gz'))
                assert record['at']['ac']==1 and record['at']['free']>72e9
                for item,actor in zip(record['rows'],reversed(p[arms]),strict=True):
                    assert item['actor']==actor and item['id']==r['id']and item['group']==group
                    row=inputs[actor][r['id']]
                    for a,k in [('hp','hp'),('won','win'),('acts','actions'),('drink','drink'),('paid','paid')]:
                        assert int(row[k])==item[a]
                    observed.update(fights=1,actions=item['acts'],ns=item['ns'])
                    result.append(item)
            summaries[group]=observed
        assert run['n']==len(result)and run['passed']==sig(result)
        meta.append(dict(area=name,verified=summaries,sample=run['n'],summary=run['passed'],
                  start=run['start'],end=run['end'],pilot=run['pilot']))
        print(name,summaries)
    if not meta[-1]['pilot']:
        assert meta[-1]['sample']==5905
        store.record(D/'UNSHARED.json',dict(scope='post-seal verification only, no fresh decisions',
            results=meta,files={f.relative_to(R.parent).as_posix():digest(f)for f in files}))
def main(*args):
    assert g and g.startswith('unshared')and not H.exists()and not W.exists()
    subprocess.run([sys.executable,'-B','-X','utf8',str(X/'unshared7.py'),'worker',*args],cwd=X,check=True)
    seal()
if __name__=='__main__':
    if sys.argv[1]=='worker':review(*sys.argv[2:])
    elif sys.argv[1]=='check':examine(*sys.argv[2:])
    else:main(*sys.argv[1:])
