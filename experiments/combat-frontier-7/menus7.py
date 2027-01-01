"""Menu experiment D. Only public evidence is used for selection. No assets or host calls."""
import policy_f6 as prior
import math
def frozen_menu(q,plan):
    if len(q['routes'])<2:return [],[]
    assert plan is not None
    k,rows,scores=plan
    assert len(rows)==len(scores)==len(q['routes'])
    assert all(a==b['actions']for a,b in zip(q['routes'],rows))
    assert all(math.isfinite(x)for x in scores)
    return rows,scores
def card(c):return (c['kind'],c['level'],c['cost'])
def effect(b,zone=False):
    if b.get('terminal'):return ('over',b['hp'])
    key=(b['hp'],b.get('block'),tuple((e['kind'],e['hp'],e['block'],tuple(map(tuple,e['powers'])))for e in b['enemies']),
        tuple(map(tuple,b['powers'])),str(b.get('potions')))
    if not zone:return key
    return key+(tuple(card(c)for c in b.get('top',[])),tuple(card(c)for c in b.get('hand',[])),
                  tuple(sorted(card(c)for c in b.get('exhaust',[]))))
def is_discard(q,path):
    return q['actions'][path[0]]['action'].startswith('DiscardPotion')
def sorted_paths(q,rows,scores,zone=True):
    paths=q['routes'];old=q['old']
    if not rows:return []
    seen={effect(rows[paths.index(old)]['end'],zone)}if old in paths else set()
    alt=[]
    for i in sorted(range(len(rows)),key=lambda i:(-scores[i],i)):
        p=paths[i]
        if p==old or is_discard(q,p):continue
        e=rows[i]['end'];k=effect(e,zone)
        if k not in seen:alt.append(i);seen.add(k)
    return alt
def additions(q,rows,scores,strategy):
    choices=sorted_paths(q,rows,scores)
    if not choices:return []
    if strategy=='cash':
        # Restore a different resource allocation, including a same-first suffix.
        def pressure(i):
            e=rows[i]['end']
            return sum((x['hp']+x['block'])for x in e.get('enemies',[])if x['hp']>0)
        def key(i):
            e=rows[i]['end']
            return scores[i]+0.12*e['hp']-0.19*pressure(i)
        i=max(choices,key=key)
        if i!=choices[0]:choices.insert(1,choices.pop(choices.index(i)))
    return choices
def compose(q,cfg,plan):
    rows,scores=frozen_menu(q,plan)
    o=prior.menu(q,cfg);nc=cfg['restore']
    if nc==0:return o
    tier=additions(q,rows,scores,cfg['order'])
    if cfg.get('saturate')and len(q['routes'])<7:tier=[]
    base=list(zip(o['words'],o['kinds'],o['witness']))
    if not tier:return o
    if cfg['order']=='replace':
        base=[p for p in base if p[1]!='legacy']
    more=[(rows[i]['actions'],'restore',[i,scores[i]])for i in tier[:nc]]
    final=[]
    for p in base[:1]+more+base[1:]:
        if not any(u[0]==p[0]for u in final):final.append(p)
    final=final[:cfg['width']if cfg['order']=='replace'else cfg['width']+nc]
    o.update(words=[p[0]for p in final],kinds=[p[1]for p in final],witness=[p[2]for p in final],restore=tier[:nc])
    return o
