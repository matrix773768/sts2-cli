"""The outer P2 process and the combat host share the physical path; controllers see separate observations."""
from p2_8 import *
from make8 import binary
def attach():
    ss=init();lab=ss.lab
    assert lab.bridge.proc is None
    assert digest(lab.bridge.exe)==ss.BINARY_HASH
    lab.bridge.exe=binary('relay2')
    return ss
def run(ss,seed,dispatch):
    import act2_proof
    lab=ss.lab;ss.policy.begin();ss.backend.paired.select(ss.backend.W)
    lab.co=None;lab.extract={};lab.od_inputs=[];lab.od_cost=0;lab.arm='P2'
    job=ss.backend.nv.p.full(seed,infer=True,extended=True,record=True,ov_record=True,ov_epsilon=0,
        ov_control=False,act2_run=True,act2_chance=False,perf21_search=False,open=True,tree8=True,search=False)
    def score(q):raise AssertionError('old combat score requested')
    def extra(q):
        if 't8'in q:return dispatch(q['t8'])
        return lab.lanes['JB'].outer(q)
    clocks=Counter()
    start=time.perf_counter_ns()
    w,menus,_=lab.bridge.run(job,score,extra,clocks)
    wall=time.perf_counter_ns()-start
    assert not menus and not w['search_log'] and w['world']==seed
    if len(w['tape'])!=w['steps']:
        assert len(w['tape'])==w['steps']+1 and w['status'] not in ('Death','Boss2Clear')
        w['attempted']=w['tape'].pop()
    # Frozen outer policy has its own named event handler. Verify that every such
    # record belongs to a noncombat EventChoice outside the new search.
    for mark in w['act2_fallbacks']:
        assert mark['mode']=='native_fixed_blind_sweep'
        row,=[r for r in w['rows']if r['step']==mark['step']]
        assert row['action']==mark['native'] and row['menu'][row['action']].startswith('EventChoice')
    valid=w['status']in ('Death','Boss2Clear')
    before=time.perf_counter_ns()
    proof=None
    if valid:
        assert len(w['settled'])==len(w['ov_fights'])
        proof=act2_proof.verify(lab,seed,w,dict(b_receipts=[],c_receipts=[]),'off',lambda *_:True,act2=True)
        ss.backend.rp_collect.same(w,ss.backend.paired.TRACE.run(seed,w['tape']))
    evidence=dict(status=w['status'],valid=valid,proof=proof,wall=wall,proof_ns=time.perf_counter_ns()-before,
        od_ns=lab.od_cost,outer=lab.bridge.requests,clocks=clocks,event_choices=w['act2_fallbacks'],attempt=w.get('attempted'),
        world={k:w[k]for k in ('steps','world','status','tape','settled','ov_fights','ov_end','hash','act2_milestones')})
    return evidence
def control(n):
    # Developer playback test only. No old combat actions available in a research decision.
    ss=attach();stats=[]
    try:
        for i in range(n):
            base=get(f'p2/dev/{i:04}.gz')['world'];tape=base['tape']
            def recorded(q):
                if q['prefix']is not None:assert q['prefix']==tape[:q['step']]
                return tape[q['step']]
            a=run(ss,registry('dev')[i]['seed'],recorded)
            assert a['valid']
            for k in base:assert base[k]==a['world'][k],k
            stats.append(dict(n=len(base['settled']),tape=sha(raw(tape)),proof=sha(raw(a['proof'])),wall=a['wall']))
            info('same',i+1,len(base['settled']))
    finally:ss.lab.close()
    save('control.json',dict(pin=digest(binary('relay2')),rows=stats,pins=pins()))
if __name__=='__main__':control(int(sys.argv[1]))
