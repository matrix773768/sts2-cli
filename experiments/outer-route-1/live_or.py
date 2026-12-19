"""Public route/camp channel only, with the DEPLOY-1 common combat and outside proof chain."""
from base_or import *
import od_live as live
from od_live import nv,co
import od_run
def verify(s,w,scope,*,act2):
    lab=nv.LAB
    live.outside(s,w,scope,act2=act2)
    pending={m['step']:(m,q) for m,q in zip(lab.bridge.requests,lab.od_inputs,strict=True)}
    for row in w['rows']:
        t=row['step']
        n=row['action']
        d=row['ov']
        k=d['kind']
        if k in ('route','rest') and lab.arm!='L':
            m,q=pending.pop(t)
            assert q['decision']==d and q['legal']==row['menu'] and q['mask']==row['mask']
            assert q['public']==row['ov_pre'] and m['base']==d['base'] and m['choice']==n
            assert q['nodes']==w['maps'][row['pre']['map']]
            if lab.legal:
                assert q['seen']==[[f['floor'],f['room'],f['enc']] for f in w['settled'] if f['entry_step']<t]
        else:assert n==d['base']
        if k=='fixed':continue
        opts=d['candidates']
        assert len(set(x['id'] for x in opts))==len(opts)
        assert all(x['action']==row['menu'][x['id']] and x['id']!=row['mask'] for x in opts)
        x,=[z for z in opts if z['id']==n]
        if x['projection']:
            assert all(row['ov_post'][tag]==val for tag,val in x['projection'].items()),(s,t)
        if k=='route':
            assert all(z['node'] in row['ov_pre']['moves'] for z in opts)
            assert w['maps'][row['pre']['map']][x['node']][0]==row['ov_post']['pos']
    assert not pending
def setup(role):
    global actor
    guard()
    od_run.live=live
    if role=='control':co.binary=lambda:co.open_pin(load(Y/'build.json')['binary'])
    final=role in ('checked','measure','confirm','reverse')
    if final:co.binary=lambda:co.open_pin(load(U/'legal/build.json')['binary'])
    lab=live.runtime(U,role=='control' or final)
    lab.legal=final
    prev=lab.bridge.run
    actor=None
    if role not in ('control','parity'):
        from planner_or import Planner
        if role!='checked':actor=Planner('initial' if role=='pilot' else 'updated')
    def control(q):
        if lab.legal:assert 'seen' in q
        tick=time.perf_counter_ns()
        x,m=actor.decide(lab.arm,q)
        lab.od_cost+=time.perf_counter_ns()-tick
        lab.od_inputs.append(q)
        return x,m
    def bridge(job,*args,**kw):
        lab.bridge.controller=control
        return prev(dict(job,od=True,od_cards=False,or_menu=lab.arm!='L',or_pc=lab.arm[0] in 'PV'),*args,**kw)
    lab.bridge.run=bridge
    if role!='control':lab.verify_outside=verify
def play(role,s,arm):
    if actor:actor.begin()
    a=live.play(s,arm)
    if a['status'] not in ('Death','Boss2Clear'):raise ValueError((s,a['status']))
    w=a['world']
    fingerprint=sig(od_run.core(a))
    if role in ('parity','checked','reverse'):
        prior=load(U/('confirm' if role=='reverse' else 'control')/f'{s}-{arm}.gz')
        assert prior['signature']==fingerprint and w['od_entries']==prior['world']['od_entries']
        assert prior['model_requests']==a['model_requests']
        for e in w['od_entries']:live.restore(w,e)
    # Compact ledger. Original search transcripts and conditional witnesses are checked in memory first.
    a['signature']=fingerprint
    a['arm']=arm
    a['query']=[dict(step=q['step'],boss=q['boss'],after=q['after'],public=sig(q['public']),nodes=sig(q['nodes'])) for q in a.pop('inputs')]
    a['result']={k:a['result'][k] for k in ('arm','invalid','queries','steps')}
    for f in w['settled']:
        f['cs']=len(f['cs'])
    w['hard']=[[z['step'],z['co']['actor'],z['co']['limit'],z['stats']['steps']] for z in w['search_log'] if 'co' in z]
    a['world']={k:w[k] for k in ('world','steps','status','settled','maps','ov_end','ov_fights','rows','od_entries','act2_milestones','tape','hard','hash')}
    return a
