"""Take one real late card decision. Frozen default policy thereafter. No future tape."""
from domain6 import *
from rp_assay6 import worker,checked,recover,gate,put5,ProcessPoolExecutor,DES,JOB
from rp_learn6 import locked,DOSE,PUBLIC,FROZEN
from rp_features3 import public
from rp_lab import receipt
from rp_chain import prefix_choice
from rp_marks import label

TRANSFER=JOB/'transfer'
LOCK=DES/'transfer.json.gz'

def design():
    assert read(PUBLIC)['frozen']==pin(FROZEN)
    fn=locked()['Q']
    panel=[]
    for seed in read(DOSE)['natural']:
        u=checked(seed)
        w=recover(u['ref'])['world']
        m=u['menus'][-1]
        step=m['step']
        row=next(t for t in w['rows'] if t['step']==step)
        state=public(row['ov_pre'],w['rows'],step)
        assert row['action']==m['history'] and row['base']==m['old_base']
        valid=all(len(c['historical_add'])==int(i!=m['skip']) for i,c in enumerate(m['options']))
        options=[dict(display=c['display'],stored=next(iter(c['historical_add']),None)) for c in m['options']]
        scores=fn(state,options,3) if valid else None
        choice=int(scores.argmax()) if valid else row['base']
        panel.append(dict(seed=seed,source=u['ref'],step=step,phase=3,prefix=sig(w['tape'][:step]),
            history=row['action'],reference=row['base'],Q=choice,options=options,sig=sig(state),
            scores=scores.tolist() if valid else None,fallback=not valid))
    put5(LOCK,dict(frozen=pin(FROZEN),panel=panel,mode='final menu only. H prior vs Q vs base. same default suffix'))

def snapshot(t):
    return {k:t[k] for k in ('hp','max','relics','native_counters','gold','potions','potion_slots','deck','instances')}

def transfer(task):
    row,name=task
    seed=row['seed']
    i=row['step']
    dest=TRANSFER/str(seed)/(name+'.json.gz')
    if dest.exists():
        v=read(dest)
        assert v['input']==row
        return pin(dest)
    gate(250000000)
    d=recover(row['source'])
    w=d['world']
    tape=w['tape'][:i]
    assert sig(tape)==row['prefix']
    deviations=[]
    def choose(req):
        if req['step']==i:
            chosen=row[name]
            if chosen not in [r['id'] for r in req['decision']['candidates']]:
                deviations.append('invalid-fallback')
                chosen=req['decision']['base']
            return receipt(req,chosen,reason='rp6-single')
        return receipt(req,req['decision']['base'],reason='reference')
    lab=worker('stage2')
    assert lab.draw is None
    result=lab.play(seed,prefix_choice(w,i,choose),tape)
    assert result['verified'] and not result['result']['invalid']
    y=result['world']
    src=next(t for t in w['rows'] if t['step']==i)
    at=next(t for t in y['rows'] if t['step']==i)
    assert all(at[k]==src[k] for k in ('ov_pre','rp_rng','menu','offers','mask'))
    assert at['action']==(at['base'] if deviations else row[name])
    assert y['tape'][:i]==tape
    future=[t for t in y['rows'] if t['step']>i]
    assert all(t['action']==t['base'] for t in future if t['ov']['kind']!='fixed')
    visits=[dict(step=t['step'],floor=t['ov_pre']['floor'],phase=t['ov_pre']['phase'],
        menu=sig([t['menu'],t['offers']]),action=t['action'],map=t['ov_pre']['pos']) for t in future]
    bouts=[]
    marks=label(result) if result['status'] in ('Death','Victory') else []
    for m in marks:
        f=next(t for t in y['ov_fights'] if t['step']==m['step'])
        before=next(t for t in y['rows'] if t['step']==m['step']-1)
        bouts.append(dict(mark=m,entry=snapshot(f['entry']),before=snapshot(before['ov_pre'])))
    summary=dict(seed=seed,arm=name,step=i,action=at['action'],deviations=deviations,
        start=snapshot(at['ov_pre']),after=snapshot(at['ov_post']),status=result['status'],
        end=snapshot(y['ov_end']),bouts=bouts,later=visits,verified=result['verified'],
        cpu=result['cpu_run']+result['cpu_proof'],tape=sig(y['tape']))
    print(seed,name,at['action'],result['status'],len(bouts),flush=True)
    return put5(dest,dict(input=row,summary=summary,full=result))

def run(workers):
    if not LOCK.exists():
        design()
    assignments=read(LOCK)['panel']
    with ProcessPoolExecutor(workers) as pool:
        records=list(pool.map(transfer,[(r,name) for r in assignments for name in ('history','reference','Q')]))
    print(put5(TRANSFER/'complete.json',dict(plan=pin(LOCK),records=records)))

if __name__=='__main__':
    run(int(sys.argv[1]))
