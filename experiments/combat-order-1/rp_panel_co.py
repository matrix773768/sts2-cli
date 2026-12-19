"""Cold native hidden-world perturbations and fixed dev opener check. Never score a perturbed outcome."""
from coverage_co import stage
from rp_extract_co import *
from rp_arena_co import models
def one(pair):
    r,seed=pair
    t=load(r['ref'])['item'];q=arena.load_entry(t);lab=nv.LAB
    expected=load(r['ref'])['answers']['ALL96-'+str(seed)]['world']
    summary=Counter()
    for mode in ('order','rng'):
        lab.co=('ALL',96,seed);lab.extract={}
        job=dict(q['job'],record=True,extended=True,audit_root_public=True,ov_record=True,private_challenge=mode)
        paired.select(W);lab.reset_counts(True)
        w,info=lab.run(job,'B2-NBC')
        assert not info['invalid']
        assert w['audit_root_public']==expected['audit_root_public']
        a,b=[z['search_log'][0] for z in (w,expected)]
        assert nv.without_times(a)==nv.without_times(b)
        n=b.get('chosen',b.get('chance_override'))
        m=1 if n is None else len(b['options'][n]['actions'])
        # Same convention as native_eval.isolated. Practice stores combat actions in settlement.
        w['tape']=[x[1] for x in w['settled'][0]['actions']]
        assert len(w['tape'])==w['steps'] and w['tape'][:m]==expected['tape'][:m]
        summary[mode]+=1;summary['changed_tape']+=int(expected['tape']!=w['tape'])
    v=expected['search_log'][0]
    capture={'0':[[v['actor']]]+[o['actions'] for o in v['options']]}
    lab.extract=capture;lab.co=('ALL',96,seed)
    x=arena.battle(q,W)
    assert x['certified'] and x['world']['tape']==expected['tape']
    l=x['world']['search_log'][0];d=l['co']
    for menu in d['menus']:
        native_check(menu,d['weights'],lab.co_model[seed][0])
        summary['menus']+=1;summary['changed_logits']+=int(menu['a']!=menu['u'])
    return dict(summary)
def main():
    safe();t,d=stage('dev',not (L/'development.json').exists())
    assert dict(t)==read(L/'development.json')['checks']
    a=obj(Z/'dev/audit.json.gz')
    inputs=[(r,s) for room in TIERS for r in [q for q in a['rows'] if q['room']==room and not q['issues']][:2] for s in seeds('train')]
    out,perf=runpool(inputs,one,natural,(models('dev'),),workers=2,batch=8)
    c=sum(map(Counter,out),Counter())
    assert c['menus'] and c['changed_logits']
    print(put(Z/'private.json',dict(stats=c,fixed=t,n=len(out),**perf)))
if __name__=='__main__':main()
