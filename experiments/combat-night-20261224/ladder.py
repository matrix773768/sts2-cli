"""Account for what a larger fixed cap bought. Re-measure, never price by truncating a wide run."""
from nbase import *
from ncp import csvtext
from collections import Counter,defaultdict
def key(x):
    return [(tuple(v[0]),*v[1:2],v[3],v[4])for v in x['outcomes']]
def reveal(x):
    return {(tuple(v[0]),v[1])for v in x['reveals']}
def pick(x):
    return None if x['chosen']is None else key(x)[x['chosen']]
def run(tag):
    d=T/'roots'/tag;caps=read(d/'lock.json')
    assert caps['source']=='extra'and not any(a.get('npoints') for a in caps['cfg'].values())
    cols=[x for x in caps['order'] if x.endswith('m29')]
    assert cols==sorted(cols,key=lambda x:caps['cfg'][x]['cap'])
    f=read(d/'done.gz');q=read(d/'main/second.gz');assert q['proof']==fh(d/'done.gz')
    stats=read(d/'main/groups.gz');assert fh(d/'main/groups.gz')==q['summary']
    cases=[];buckets=defaultdict(Counter);n=0;miss=[]
    for j,row in enumerate(read(d/'roster.gz')):
        ff=d/f'items/{j//128:04d}/{j}.gz';assert fh(ff)==f['files'][str(j)][0]
        rec=read(ff);z=rec['data']
        if not z:continue
        p,w=z['P'],z['W'];goal=pick(w)
        a=key(p);b=key(w);assert not(set(a)-set(b))
        same=goal is not None and goal in a
        selected=goal is not None and not same
        n+=1;first=None;lastwin=0;previous=[];prev=set()
        for name in cols:
            x=z[name];here=key(x);quota=caps['cfg'][name]['cap']
            v=reveal(x);changed=goal in here
            reference=(here==b[:len(here)]and x['reveals']==w['reveals'][:len(x['reveals'])])
            hits=sum(y[1]=='win'for y in here)
            if not reference:miss.append([j,name])
            first=quota if first is None and changed else first
            for layer in ['all','P_exhausted'if p['stats']['budget_frontiers']else'P_complete',
                'W_new'if selected else'P_offers'if same else'no_target',row['cell']]:
                buckets[name,layer].update(dict(roots=1,certified_prefix=int(reference),native=x['stats']['steps'],
                     new_end=len(set(here)-set(previous)),new_C=sum(y[1]=='C' for y in set(here)-set(previous)),
                     new_win=sum(y[1]=='win'for y in set(here)-set(previous)),first_win=int(hits>0 and not lastwin),
                     new_draw=sum(a[1]=='unknown_draw'for a in v-prev),new_other=sum(a[1]!='unknown_draw'for a in v-prev),
                     new_pick=int(changed and goal not in previous),first_exclusive=int(selected and changed and goal not in previous),
                     has_win=int(bool(hits)),same_pick=int(goal is not None and pick(x)==goal),
                     same_lead=int(x['lead']==w['lead']),same_choice=int((pick(x),x['lead'])==(pick(w),w['lead'])),
                     score=x['bill']['crows'],calls=x['bill']['calls'],paid=x['bill']['strategy'],cycle=x['bill']['cycles'],
                     gen=x['bill']['proposal'],wall=x['bill']['wall'],unresolved=x['stats']['invalid']))
            previous,prev,lastwin=here,v,hits
        if selected:
            assert first
            tips=[x[0]for x in a]
            overlap=max([k for k in range(1,len(goal[0])+1)if any(y[:k]==goal[0][:k] for y in tips)]or[0])
            bpos=b.index(goal)
            cases.append(dict(id=j,cell=row['cell'],enc=row['enc'],hp=goal[2],length=len(goal[0]),target_type=goal[1],
                  overlap=overlap,same_first=int(overlap>0),width_rate=first,end_index=bpos,price=p['bill']['strategy'],paid=w['bill']['strategy']))
    summ=[]
    for name in cols:
        a=stats[name]['all'];g=buckets[name,'all']
        assert a['cost']==g['paid']and g['roots']==a['roots']and a['invalid']==0
        for (arm,layer),t in buckets.items():
            if arm!=name:continue
            ref=cols.index(name);old=buckets[cols[ref-1],layer] if ref else Counter()
            charge=(t['paid']-old['paid'])/1e6
            summ.append(dict(name=arm,cell=layer,width=caps['cfg'][name]['cap'],**t,
                policy_ms=t['paid']/1e6/t['roots'],proposal_ms=t['gen']/1e6/t['roots'],extra_ms=charge,
                per_new_goal_ms=charge/t['first_exclusive'] if t['first_exclusive'] and charge>0 else None))
    assert len(cases)==stats['W']['all']['exclusive']==sum(z['first_exclusive']for z in summ if z['cell']=='all')
    out=dict(proof=q['proof'],reader=fh(Path(__file__)),eligible=n,prefix_exceptions=miss,
       added=put(D/'LADDER.csv',csvtext(summ)),missed=put(D/'LADDER-EXCLUSIVE.csv',csvtext(cases)))
    put(D/'LADDER.json',out)
    print(n,len(miss),len(cases),Counter(x['width_rate']for x in cases),Counter(x['cell']for x in cases),sum(x['same_first']for x in cases))
if __name__=='__main__':run('ladder')
