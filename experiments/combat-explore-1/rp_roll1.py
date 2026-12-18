"""One immutable receipt per assigned production trajectory."""
from policy1 import *
import rp_fight as rt
from observe import paths
def setup1(arm=True):
    global lab
    rt.Z=Z  # CE1 runtime only
    if arm:
        rt.binary=lambda name:open_pin(read(Z/'build.json')['binary']) if name=='rep22_act2_1' else ent.binary(name)
    rt.setup();lab=rt.nv.LAB
    if arm:install(lab,rt.nv)
    prior();frozen_rules()
def perform(t,off=False):
    start=rt.meter();q,x=request(t);z=rt.pre.ask(q)
    assert sig(z)==t['root'],t
    checkroot(t,z)
    rt.slot.write_bytes(packed(q));r=rt.job_for(q,z)
    ctrl=Policy(t) if t['explore'] and not off else None
    lab.policy=ctrl;rt.nv.last_answer=None
    a=rt.arena.battle(r,W);w=a['world']
    assert a['certified'] and a['tensor']==WEIGHT['hash'] and w['audit_root_public']==dict(board=z['opening'],menu=z['legal'],masked=z['mask'],deck=z['entry']['deck'])
    f,=w['settled']
    bad=[s for item in a['info']['b_receipts'] for s in item['samples'] if not s['verified']]
    req=dict(seed=q['seed'],prefix=[],tape=w['tape'],paths={str(k['step']):paths(k) for k in w['search_log']})
    tr=rt.observer.ask(req)
    assert 'failure' not in tr and tr['root']==z and tr['end']==w['ov_end']
    assert [[i,y['raw'],y['name']] for i,y in enumerate(tr['rows'])]==f['actions']
    assert [[i,b] for i,y in enumerate(tr['rows']) for b in y['cs']]==f['cs']
    if ctrl:
        assert [v['step'] for v in ctrl.changes]==[k['step'] for k in w['search_log'] if 'ce1' in k]
        for v in ctrl.records:
            i=v['step'];row=tr['rows'][i]
            assert v['t']==row['turn'] and v['q']['paths']==row['paths']
            if v['selected']>=0:
                p=v['action'];assert p==w['tape'][i:i+len(p)] and p!=v['q']['original']
    return dict(task=t,answer=a,trace=tr,policy=ctrl.log() if ctrl else None,cpu=rt.meter()-start,
          status='inner' if bad else 'FULL',errors=[[s.get('status'),s.get('rejected_public_fields')] for s in bad])
def run(arg):
    phase,t=arg;path=Z/phase/'battles'/(t['unit']+'.json.gz')
    if path.exists():
        old=obj(path);assert old['task']==t;return pin(path),old['status']
    safe()
    try:z=perform(t)
    except Exception:
        error=traceback.format_exc()
        print(t['unit'],error[-950:],flush=True)
        put(Z/'errors'/f'{time.time_ns()}.json.gz',dict(t=t,failure=error,partial=getattr(rt.nv,'last_answer',None)))
        raise
    return put(path,z),z['status']
def main(phase):
    safe()
    if phase!='pilot':
        from scratch_ce1 import verify_locked
        verify_locked()
    seq=pilot_data(phase)
    out,m=runpool([(phase,t) for t in seq],run,setup1,(),workers=7)
    c=Counter(y for p,y in out)
    print(c,m,flush=True)
    print(put(Z/phase/'roll.json',dict(counts=c,raw=[v[0] for v in out],roster=pin(Z/(phase+'-roster.json')),**m)))
if __name__=='__main__':main(sys.argv[1])
