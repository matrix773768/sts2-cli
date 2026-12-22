"""Post-hoc only: can the first observed action invalidate a deployed rule?"""
from latent_rules import *
def run():
    data=unpack(F/'witness.gz')
    cases=unpack(F/'public.gz');labels=unpack(F/'decisions.gz')
    metrics=[r for r in labels if r['arm']=='shared1']
    rules=readtab('latent-fit')
    cards=js(F/'actions.json')
    order=js(F/'classes.json')['order']
    stats=[]
    for item in data:
        name=item['name']
        if not item['seen']:continue
        idx=order[0]
        p=F/'screen'/item['file']
        cmd=unpack(p/'commands.gz')[0]
        tree=unpack(p/'raw0.gz')[0];start,u=[next(r for r in tree if r[0]==k)for k in (0,1)]
        x=tuple(start[j]for j in (3,4,5,2,6,7))+(0,0)
        learned=next(r for r in rules if r['arm']=='shared1'and r['entity']==name)
        expected=prefix_transition(x,cards[name],(int(learned['rule']),2,item['seen'][str(idx)]['delta']))
        observed=[u[j]for j in (3,4,5,2,6,7)]
        differences=[j for j,v in enumerate(observed) if v!=expected[j]]
        idx=[k for k,w in enumerate(cases)if w['name']==name]
        stats.append(dict(name=name,alarm=bool(differences),coordinates=str(differences),expected=repr(expected[:6]),observed=repr(observed),query=len(idx),bad=sum(1-metrics[j]['entire']for j in idx)))
    table('latent-alarm',stats)
    print([r for r in stats if r['alarm']])
if __name__=='__main__':
    with job('latent-screen-monitor'):run()
