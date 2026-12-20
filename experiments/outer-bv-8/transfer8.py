"""Post hoc transport diagnostics. Read frozen snapshots, never grant an online actor access to any drawn target."""
from bv import *
from evidence8 import *
import public8 as pub,draw
from collections import Counter
def compare_panel():
    from scoring import Reader
    actor=Reader('main')
    params=load(OUT/'panel-lock.json')
    assert actor.identity==params['model'] and digest(U/'predictions/panel.gz')==params['predictions']
    groups={r['group']:r for r in load(U/'analysis/panel.gz')}
    plan=load(draw.path_of('panel',0))
    # Recompute all five public outputs. Check original target slice against the pre-battle lock.
    rows=[];lookup=load(U/'predictions/panel.gz')['predictions']
    training={s for p in (U/'catalog/training').glob('*.gz') for x in load(p)['assigned'] if x['accepted'] for s in x['builds']}
    for t,m in zip(plan['tasks'],lookup,strict=True):
        if t['kind']!='A' or t['group'] not in groups:continue
        g=groups[t['group']]
        s=t['seed'];j=t['step'];a=load(U/f'panel/{s}-L.gz')
        v=next(x for x in a['query'] if x['step']==j)
        event=next(r for r in pub.candidates(a) if r['step']==j)
        choice=actor.choose(pub.query(a['world'],event,v),'L')
        assert np.array_equal(np.array(choice['raw'])[:,:,choice['targets'].index(m['enemy']),:],m['pred'])
        y=np.array(g['y'])
        base=choice['choice']
        assert base==g['base']
        for arm,ix in dict(choice['picks'],specific=g['measures']['ensemble']['choice']).items():
            vals=g['measures']['ensemble']['net']
            rows.append(dict(seed=s,step=j,target=t['target'],act=t['act'],stage=draw.segment(t['t']),
                arm=arm,spent=y[ix],gain=y[base]-y[ix],expected=vals[base]-vals[ix],skip=int(ix==3),
                different=int(ix!=base),novel=int(not training.intersection(m['fingerprints']))))
    out={}
    for arm,items in group(rows,lambda x:x['arm']).items():
        out[arm]={}
        for name,x in subsets(items,dict(target=lambda r:r['target'],stage=lambda r:r['stage'],act=lambda r:r['act'],
            novel=lambda r:r['novel'],changed=lambda r:r['different'])):
            out[arm][name]=dict(gain=cluster(x,lambda v:v['gain']),pred=np.mean([v['expected'] for v in x]),
                skip=np.mean([v['skip'] for v in x]),switch=np.mean([v['different'] for v in x]))
    filecheck(U/'analysis/marginal.gz',rows)
    return out
def first():
    rows=load(OUT/'first.json.gz')['rows']
    pairs={};index={}
    def typ(r):
        if r['choice_A']==r['skip']:return 'A_skip'
        if r['choice_B']==r['skip']:return 'B_skip'
        return 'different_cards'
    def summarize(items):
        decided=[r for r in items if '?' not in (r['A'],r['B'])]
        return dict(n=len(items),observed=len(decided),rescue=sum(r['A']>r['B'] for r in decided),
            lost=sum(r['A']<r['B'] for r in decided),net=sum(r['A']-r['B'] for r in decided))
    for k,p in group(rows,lambda r:r['pair']).items():
        pairs[k]={name:summarize(sub) for name,sub in subsets(p,dict(type=typ,act=lambda r:r['act']))}
        if k=='P-L':
            # Deterministic index of unchanged results with large changes in final deck, including both losses and wins.
            trace=load(OUT/'receipts.json.gz')['rows']
            for val in [0,1]:
                hits=[]
                for r in p:
                    if r['A']==r['B']==val:
                        ents=[]
                        for arm in ['P','L']:
                            obs=next(q for q in trace if q['seed']==r['seed'] and q['arm']==arm)
                            b=next((e for e in obs['entries'] if e['act']==2),None)
                            if b:ents.append(b)
                        if len(ents)==2 and abs(ents[0]['cards']-ents[1]['cards'])>=3:hits.append((r,ents))
                if hits:
                    event,entries=min(hits,key=lambda z:z[0]['seed'])
                    index[str(val)]=dict(eligible=len(hits),seed=event['seed'],first=event,entries=entries)
    return dict(pairs=pairs,unchanged=index)
def paired_boss():
    q=load(OUT/'boss-index.json.gz')['rows']
    entries={(e['seed'],e['arm']):e for e in q if e['act']==2}
    out={}
    for name in ['P-L','F-L','P-F','T-P','T-L']:
        pairs=[]
        for s in load(OUT/'confirmation-lock.json')['seeds']:
            a,b=[entries.get((s,arm)) for arm in [name[0],name[2]]]
            if a and b:
                assert a['enemy']==b['enemy']
                pairs.append(dict(seed=s,enemy=a['enemy'],**{key:a[key]-b[key] for key in
                    ['win','hp','pot','up','cards','relics','cap','damage','spent']}))
        stats={key:cluster(pairs,lambda x:x[key]) for key in ['win','hp','pot','up','cards','relics','cap','damage','spent']}
        assert len(pairs)==load(OUT/'boss.json')[name]['act/2']['n']
        out[name]=stats
    return out
def main(name):
    assert name=='audit'
    out=compare_panel()
    result=dict(primary=digest(OUT/'paired.json'),panel=out,first=first(),common=paired_boss())
    filecheck(OUT/'transfer.json',result)
    print({k:v['all']['gain'] for k,v in out.items()})
if __name__=='__main__':run(main)
