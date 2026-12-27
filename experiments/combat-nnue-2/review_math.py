"""Independent trajectory replay, price checks and original-policy cost control."""
from stats2 import *
from contextlib import ExitStack
def review():
    plan=get('plan.json')
    tally=Counter()
    groups=get('dev.gz')['groups']
    t=base()
    seen=set(get('dev.gz')['excluded'])
    all_ids={}
    for group,part in groups.items():
        for r in part:
            assert r['donor'] not in seen
            seen.add(r['donor'])
            all_ids[r['rank']]=r
    for r,g,_ in t.verify_all(set(all_ids)):
        q=all_ids[r['rank']]
        assert t.key(r)==q['key'] and t.donor(r)==q['donor'] and g.x[121]==0
        assert list(g.code)==q['code'] and list(g.init)==q['state']
        tally['admissions']+=1
    with ExitStack() as stack:
        h=stack.enter_context(service('reader',plan['L']['weights']['G']))
        ledger={}
        for name in ('M','L','R','noise','screen'):
            lock=get(f'{name}/lock.json')
            assert lock==plan[name] and lock['exe']==pin(executable(lock['build']))
            for r,rolls in load_runs(name):
                guard()
                for j,z in enumerate(rolls):
                    starts=set()
                    for arm,b in z.items():
                        assert b['won'] and b['wall']>=b['ns']>0
                        tally['trajectories']+=1
                        tally['paid']+=b['paid']
                        frames=trace(h,r,b)
                        assert frames[0]==r['state']
                        spent=0
                        first=True
                        for pos,(rawstep,s) in enumerate(zip(b['steps'],frames,strict=True)):
                            step=unpack(rawstep)
                            if pos==0:starts.add(tuple(step[k] for k in ['state','base','blen','bpaid','count']))
                            assert not step['ix'] or step['auto']
                            spent+=step['paid']
                            tally['actions']+=step['length']
                            tally['decisions']+=1
                            tally['fallbacks']+=int(step['cuts']>0)
                            if arm in ('G','old','other','small','once','mu'):
                                assert not step['trials'] and not step['plans']
                            if arm=='mu' or arm=='once' and not first:
                                assert step['ix']==0 and not step['calls']
                            if step['ix']==0:
                                assert (step['word'],step['length'],step['paid'])==(step['base'],step['blen'],step['bpaid'])
                            if arm in ('mu','once','G','T') and (j==0 or arm in ('G','once')):
                                mode='mu' if arm=='once' and not first else 'G' if arm=='once' else arm
                                key=(r['key'],tuple(s),mode)
                                proj=[step[k] for k in D[:17]]
                                if key in ledger:
                                    assert ledger[key]==proj
                                    tally['repeats']+=1
                                else:
                                    ledger[key]=proj
                                    v=send(h,'menu',r,*s,mode,12,24)
                                    opt=[dict(zip(A,e,strict=True)) for e in v['A']]
                                    assert v['D'][0][:17]==proj
                                    assert opt[0]['word']==step['base'] and opt[0]['paid']==step['bpaid']
                                    if step['auto'] and mode!='mu' and not step['cuts']:
                                        assert min(opt,key=lambda q:q['total'])['ix']==step['ix']
                                        for q in opt:
                                            assert q['total']>=q['paid']*1000*step['n']
                                            if q['won']:assert q['total']==q['paid']*1000*step['n']
                                        if mode=='T' and pos==0 and j==0:
                                            q=send(h,'price',r,*s,12,24,0x625207,999)
                                            assert [sum(u[5:])*1000 for u in q['Q']]==[x['total'] for x in opt]
                                            tally['t0menus']+=1
                                    tally['cold']+=1
                                    tally['legal']+=len(opt)
                            if step['auto']:first=False
                        assert spent==b['paid']
                    assert len(starts)==1
            print(name,dict(tally),flush=True)
    save(DOC/'REPLAY.json',tally)
def speed():
    # Additional paired timing. A pure cheap10 call is sufficient for mu.
    # Accumulate job CPU over full blocks to avoid single-decision tick granularity.
    plan=get('plan.json')
    entries=list(load_runs('L'))
    times=[]
    with service('r2',plan['L']['weights']['G']) as h:
        send(h,'act',entries[0][0],'mu',12,24)
        for room in ['Normal','Weak']:
            cases=[(r,v) for r,z in entries if r['room']==room for v in z]
            for rep in range(3):
                arms=['bare','mu','once','G']
                for a in arms[rep:]+arms[:rep]:
                    k='mu' if a=='bare' else a
                    st=stamp()
                    wall=0
                    for r,v in cases:
                        b=battle(h,r,k,1 if a=='bare' else 12,24,v[k]['salt'])
                        assert [x[3:6] for x in b['steps']]==[x[3:6] for x in v[k]['steps']]
                        assert b['paid']==v[k]['paid'] and b['last']==v[k]['last']
                        wall+=b['wall']
                    cost=duration(st,stamp())
                    times.append(dict(room=room,n=len(cases),repeat=rep,arm=a,wall=wall/len(cases)/1e6,
                       block_wall=cost['wall']/len(cases)/1e6,cpu=cost['cpu']/len(cases)/1e6))
    table('TIMING.csv',times)
if __name__=='__main__':(speed if sys.argv[1]=='speed' else review)()
