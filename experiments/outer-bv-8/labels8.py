"""BV8 supervision is separate from entry encoding. Each label points to its own verified trace."""
from bv import *
import public8 as pub
from collections import Counter,defaultdict
from itertools import chain
ORD=('Normal','Weak')
ROOMS=ORD+('Elite','Boss')
BLOCKS=('ordinary','elite','elite0','elite1','elite2')
YF=[x+'_'+k for x in BLOCKS for k in ('mean','event','count')]+['boss_hp','boss_loss','boss_kill','reach','clear','both']
BINARY=(1,4,7,10,13,17,18,19,20)
SCALE=[20.,1.,4.]*5+[80.,40.,1.,1.,1.,1.]
def features(p,t,seen):
    # Never include actual future enemies in ordinary features. Only the public next-bag marginal.
    law=pub.first_mixture(p,seen)
    return dict(state={k:p[k] for k in ('deck','hp','max','gold','region','act','native_counters','potion_slots','potions',
              'belt','ascension','boss','monster_visits')},t=t,bag=law)
def future(a,r):
    w=a['world'];t=r['step'];act=r['ov_pre']['act']
    decided=a['status']!='ActionLimit' or w['ov_end']['act']>act
    entry=next((m for m in w['od_entries'] if m['act']==act),None)
    won=bool(w['act2_milestones']['boss'+str(act)])
    e=pub.pool().names[pub.region(r['ov_pre'])]['Elite']
    tail=[f for f,b in zip(w['settled'],w['ov_fights']) if b['entry']['act']==act and f['entry_step']>t]
    assert not entry or entry['step']>t
    values=[]
    for k in BLOCKS:
        group=[f for f in tail if (f['room'] in ORD if k=='ordinary' else f['room']=='Elite' if k=='elite' else f['enc']==e[int(k[-1])])]
        n=len(group)
        mean=sum(f['entry']-f['hp'] for f in group)/n if n and decided else None
        values.extend([mean,int(n>0) if n or decided else None,n if decided else None])
    boss=next((f for f in tail if f['room']=='Boss'),None)
    if boss:
        assert entry and entry['boss']==boss['enc'] and bool(boss['win'])==won
    values.extend([entry['hp'] if entry else None,entry['hp']-boss['hp'] if boss else None,
            int(won) if entry and decided else None,int(bool(entry)) if entry or decided else None,
            int(won) if decided else None,int(a['status']=='Boss2Clear') if act==1 and a['status']!='ActionLimit' else None])
    assert len(values)==len(YF)
    return values

def natural(a,only=None):
    # Branch supervision begins at the intervention. Do not replicate a shared historical prefix.
    w=a['world'];s=a['seed'];rows=[];cf=[];by={}
    query={v['step']:v for v in a['query']}
    for r in w['rows']:
        t=r['step'];p=r['ov_pre'];i=p['act']
        if t in query and query[t]['boss'] and not query[t]['after']:
            x=query[t]['boss']
            assert by.setdefault(i,x)==x
    for j,(m,f) in enumerate(zip(w['ov_fights'],w['settled'])):
        t=m['step'];p=m['entry'];act=p['act']
        if f['room'] not in ROOMS or (only!=None and t<=only):continue
        if act not in by:continue
        assert p['hp']==f['entry'] or p['hp']>0
        seen=pub.history(w,t)
        ms=sum(k in ORD and (b>16)==(act==2) for b,k,_ in seen)
        es=sum(k=='Elite' and (b>16)==(act==2) for b,k,_ in seen)
        state=dict(p,hp=f['entry'],boss=by[act],monster_visits=ms,elite_visits=es)
        if not 0<state['hp']<=state['max']:continue
        enc=f['enc'] if f['room'] not in ORD else f['room']
        if enc not in pub.targets(state):continue
        stage=pub.progress(p,w['maps'][act-1])
        rows.append(dict(x=features(state,stage,seen),enemy=enc,seed=s,step=t,source='branch' if only!=None else 'natural',
                 y=[f['entry']-f['hp'],int(not f['win']),f['potions']],actual=f['enc']))
    for r in pub.candidates(a):
        t=r['step'];p=r['ov_pre'];act=p['act']
        if only!=None and t<only:continue
        # Only actual picked, verified post-state with PRE-decision progress and public target.
        after=dict(r['ov_post'],boss=query[t]['boss'])
        assert not query[t]['after'] and after['deck']==pub.post(r)[r['action']]['deck']
        if after['act']!=p['act'] or after['hp']<=0:continue
        stage=pub.progress(p,w['maps'][r['pre']['map']])
        cf.append(dict(x=features(after,stage,pub.history(w,t)),enemy=by[act],seed=s,step=t,
            source='branch' if only!=None else 'natural',action=r['action'],y=future(a,r)))
    return rows,cf
def standardize(p):
    slots=[(i,n) for i,n in zip(p['potion_slots'],p['potions']) if n=='FairyInABottle']
    return dict(p,hp=p['max'],potion_slots=[i for i,n in slots],potions=[n for i,n in slots])
def assays(t,rec,parent):
    import draw
    p,states,requests,law=draw.bind(t,parent)
    result=[]
    for j,row in enumerate(rec['rows']):
        for i,z in enumerate(row):
            st=dict(states[i],boss=t['boss'])
            if t['protocol']=='N':st=standardize(st)
            assert st['hp']==z['hp']
            enc=pub.ordinary(st) if t['target']=='O' else z['enemy']
            assert enc in pub.targets(st)
            result.append(dict(x=features(st,t['t'],pub.history(parent['world'],t['step'])),enemy=enc,
                seed=t['seed'],step=t['step'],source=t['kind'],group=t['group'],fold=j,ix=i,
                y=[z['net'],int(not z['win']),z['spent']],actual=z['enemy']))
    return result
