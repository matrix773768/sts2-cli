"""Research-only two-act card controller. No change to P2 scoring, engine pins or subsequent actions."""
from bv import *
import traceback,gc
from concurrent.futures import ProcessPoolExecutor
def verify(seed,w,scope,*,act2):
    live.outside(seed,w,scope,act2=act2)
    pending={m['step']:(m,q) for m,q in zip(lab.bridge.requests,lab.od_inputs,strict=True)}
    assert len(pending)==len(lab.od_inputs)
    for x in w['rows']:
        step,n,d=x['step'],x['action'],x['ov']
        k=d['kind']
        if k in ('card','route','rest'):
            m,q=pending.pop(step)
            assert m['choice']==n and m['base']==d['base'] and q['step']==step
            assert q['public']==x['ov_pre'] and q['decision']==d
            assert q['legal']==x['menu'] and q['mask']==x['mask']
            assert q['nodes']==w['maps'][x['pre']['map']]
            assert q['seen']==[[f['floor'],f['room'],f['enc']] for f in w['settled'] if f['entry_step']<step]
        else:assert n==d['base']
        if k=='fixed':continue
        opts=d['candidates']
        assert len({v['id'] for v in opts})==len(opts)
        assert all(v['id']!=x['mask'] and v['action']==x['menu'][v['id']] for v in opts)
        chosen,=[v for v in opts if v['id']==n]
        if chosen['projection']:assert all(x['ov_post'][a]==b for a,b in chosen['projection'].items()),(seed,step)
        if k=='route':
            assert all(v['node'] in x['ov_pre']['moves'] for v in opts)
            assert w['maps'][x['pre']['map']][chosen['node']][0]==x['ov_post']['pos']
    assert not pending

def choose(q):
    d=q['decision'];k=d['kind']
    if k!='card':return planner.decide(q)
    base=d['base']
    reason=qualify(q)
    if reason=='binding':raise ValueError('native card identity')
    out=dict(step=q['step'],kind='card',base=base,choice=base,reason=reason)
    if reason=='candidate':
        if forced and q['step']==forced[0]:
            assert sig(q)==forced[2]
            out.update(choice=forced[1],forced=True)
        elif loaded:
            out.update(loaded.choose(q,arm))
    return out['choice'],out
def start(model=None):
    global planner,live,lab,engine,runner,qualify,loaded
    import od_live as live,od_run as runner
    from od_models import qualify
    from OuterRoute import session as engine
    protect()
    runner.live=live
    planner=engine.P2()
    lab=live.runtime(U)
    old=lab.bridge.run
    def control(q):
        t=time.perf_counter_ns()
        pair=choose(q)
        lab.od_cost+=time.perf_counter_ns()-t
        lab.od_inputs.append(q)
        return pair
    def bridge(job,*args,**kw):
        lab.bridge.controller=control
        return old(dict(job,od=True,od_cards=True,or_menu=True,or_pc=True),*args,**kw)
    lab.bridge.run=bridge
    lab.verify_outside=verify
    loaded=None
    if model:
        from scoring import Reader
        loaded=Reader(model)

def play(s,k,force=None):
    global forced,arm
    forced=force;arm=k
    assert k=='L' or loaded
    planner.begin()
    import prefix8
    a=prefix8.run_full(engine,live,s)
    assert a['status'] in ('Death','Boss2Clear','ActionLimit')
    w=a['world']
    a['signature']=sig(runner.core(a))
    a['arm']=k
    a['forced']=force
    a['model']=loaded.identity if loaded else None
    if force:assert sum(bool(m.get('forced')) for m in a['model_requests'])==1
    a['query']=[dict(step=q['step'],boss=q['boss'],after=q['after'],hash=sig(q),
            **({tag:q[tag] for tag in ('offers','bundle','enchant')} if q['decision']['kind']=='card' else {}))
            for q in a.pop('inputs')]
    a['result']={k:a['result'][k] for k in ('arm','invalid','queries','steps')}
    w['hard']=[[z['step'],z['co']['actor'],z['co']['limit'],z['stats']['steps']] for z in w['search_log'] if 'co' in z]
    a['world']={k:w[k] for k in ('world','steps','status','settled','maps','ov_end','ov_fights','rows','od_entries','act2_milestones','tape','hard','hash','cards')}
    return a
def one(args):
    phase,s,k,force=args
    safe();start_time=time.time()
    output=U/phase/f'{s}-{k}.gz'
    try:
        if not output.exists():
            a=play(s,k,force)
            if phase in ('parity','takeover','reverse'):
                for ent in a['world']['od_entries']:live.restore(a['world'],ent)
            save(output,a)
        else:a=load(output)
        assert a['seed']==s and a['arm']==k and a['verified'] and a['verification']=='FULL'
        assert a['forced']==force and a['model']==(loaded.identity if loaded else None)
        return [s,k,output.relative_to(U).as_posix(),digest(output),output.stat().st_size,time.time()-start_time,a['cpu'],a['od_ns']]
    except Exception:
        put(U/'incidents'/f'{s}-{k}-{time.time_ns()}.json',dict(args=args,trace=traceback.format_exc()))
        raise
    finally:gc.collect(0)
def baseline(s):
    from OuterRoute import Official
    with Official() as session:w,r=session.actual(s)
    assert r['verified']
    prior=load(U/f'parity/{s}-L.gz')
    assert r['signature']==prior['signature'],s
    assert all(prior['world'][t]==w[t] for t in ['ov_fights','ov_end','tape','rows','od_entries','act2_milestones'])
    assert r['model_requests']==[x for x in prior['model_requests'] if x['kind']!='card']
    return dict(seed=s,signature=r['signature'],n=len(w['tape']))
def main(phase,*params):
    with mutex(phase):
        ids=roles()['engineering']
        if phase=='base':
            result=[baseline(s) for s in ids[:3]]
            put(OUT/'parity.json',result)
            print('P2 matched',result)
            return
        assert phase=='parity'
        begin=time.time()
        with ProcessPoolExecutor(4,initializer=start) as pool:
            rows=list(pool.map(one,[(phase,s,'L',None) for s in ids[:8]]))
        put(U/'parity.json',dict(rows=rows,wall=time.time()-begin))
        print('research P2 matched FULL',len(rows),time.time()-begin)
if __name__=='__main__':run(main)
