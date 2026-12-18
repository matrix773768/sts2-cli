"""Event-level facts, one row per fight/card ID/level, never impute draws from hand or C."""
from cards import *
from concurrent.futures import ProcessPoolExecutor
import gc
def init():
    gc.disable()
def target(k):
    if k in ('Inflame','SetupStrikeCard','FightMe','Dominate','Flex','Prowess'):return 'Strength'
    return {'Caltrops':'Thorns','EternalArmor':'Plating','StoneArmor':'Plating'}.get(k,k.removesuffix('Card'))
def facts(deck,rs,events,cs):
    seen=defaultdict(list);available=defaultdict(list);used=defaultdict(list)
    opening=set(map(tuple,deck));types={x[0]:x[2] for x in opening}
    generated=set();auto=set();drawn=set();normal=set();other=set();declared=set()
    direct=defaultdict(list);revealed=set();val=[];auto_log=defaultdict(set);attacks=set()
    for t,r in enumerate(rs):
        h=hand(r)
        for k,l,ty in set(h):
            types[k]=ty;seen[k,l,ty].append(t)
        ls={a:h[i] for a,i in r['cards']}
        for c in set(ls.values()):available[c].append(t)
        c=ls.get(r['raw'])
        if c:
            used[c].append(t)
            if c[2]=='Attack':attacks.add(t)
        val.append(dict(r['power']))
    for t,es in events:
        for e in es:
            s=e.split(':');z,k=s[:2]
            if z in ('draw','play','generated'):
                u=(k,int(s[2]))
                if z=='generated':generated.add(u)
                if z=='draw':
                    drawn.add(u)
                    if s[3]=='1':normal.add(u)
                    else:other.add(u);revealed.add(t)
                if z=='play':
                    if s[3]=='1':auto.add(u);auto_log[t].add(k)
                    else:declared.add(u)
            if z=='hit':direct[k].append(t)
    # Event-only tokens not otherwise typed stay in the independent event ledger.
    universe=opening|set(seen)
    for k,l in generated|auto|drawn:
        if k in types:universe.add((k,l,types[k]))
    data=[]
    for c in sorted(universe):
        g=groups(c)
        if not g:continue
        k,l,ty=c;u=(k,l);plays=used[c];legal=available[c]
        n=target(k)
        proof=[];ticks=[];follow=[];future=[];exposure=[];changed=[];active=[]
        for t in plays:
            if t+1<len(rs):
                x=val[t+1].get(n,0);old=val[t].get(n,0)
                if x>old:
                    proof.append(t)
                    if n=='Strength' and any(t2>t and val[t2].get(n,0)>=x for t2 in attacks):follow.append(t)
                if ty=='Power' and x!=old:changed.append(t)
            if t in revealed:active.append(t)
            if any(i>=t for i in direct[k]):ticks.append(t)
            if any(i>=t for i in cs):future.append(t)
            if any(i>=t and dict(p).get(n,0)>0 for i,p in cs.items()):exposure.append(t)
        data.append(dict(id=k,lv=l,ty=ty,carry=int(c in opening),hand=int(c in seen),draw=int(u in drawn),
          normal=int(u in normal),extra_draw=int(u in other),generated=int(u in generated),auto=int(u in auto),
          manual_event=int(u in declared),legal=int(bool(legal)),manual=int(bool(plays)),hand_steps=len(seen[c]),
          legal_steps=len(legal),plays=len(plays),first_legal=legal[0] if legal else None,first_play=plays[0] if plays else None,
          first=int(bool(plays) and plays[0]==legal[0]),delayed=int(bool(plays) and plays[0]!=legal[0]),
          abandoned=int(bool(legal) and not plays),check=int(any(t+1<len(rs) for t in plays)),
          rise=int(bool(proof)),changed=int(bool(changed)),hit=int(bool(ticks)),hit_after_rise=int(any(i>=t for t in proof for i in direct[k])),
          hit_later_step=int(any(i>t for t in proof for i in direct[k])),follow_attack=int(bool(follow)),draw_action=int(bool(active)),
          post_C=int(bool(future)),C_n=sum(i>=plays[0] for i in cs) if plays else 0,
          visible_C=int(bool(exposure)),opening=int(c in hand(rs[0])),first_turn=rs[legal[0]]['turn'] if legal else None))
    return dict(cards=data,events_only=sorted(k for k,l in generated|auto|drawn if k not in types),
        steps=len(rs),C=len(cs),turns=rs[-1]['turn'])
def chunk(task):
    phase,i,ref=task
    p=Z/phase/'facts'/f'{i:04}.json.gz'
    if p.exists():return pin(p)
    safe();ev=fast(ref);u=fast(ev['decisions']);out=[]
    if phase=='train':
        for s,f in fast(u['raw'])['families'].items():
            for b in f['battles']:
                j=b['j'];cs={t-b['start']:p for t,p in b['cs']}
                assert cs and min(cs)>=0 and max(cs)<=b['end']-b['start']
                data=facts(b['deck'],u['rows'][str(j)],ev['events'][str(j)],cs)
                out.append(dict(j=j,seed=int(s),room=b['g'],policy='train',**data))
    else:
        d0=fast(read(Z/phase/'routes.json')['refs'][i]);assert d0['world']==u['world']
        world=fast(u['world']);e=fast(world['entry'])
        deck=[[c['kind'],c['level'],c['card_type']] for c in e['public']['deck']]
        for name,a in world['a'].items():
            assert all({k:v for k,v in x.items() if k!='paths'}=={k:v for k,v in y.items() if k!='paths'}
                  for x,y in zip(u['rows'][name],d0['rows'][name],strict=True))
            f=a['world']['settled'][0]
            data=facts(deck,u['rows'][name],ev['events'][name],{t:q['powers'] for t,q in f['cs']})
            out.append(dict(j=e['j'],seed=e['seed'],room=e['room'],policy=name,**data))
    return put(p,dict(source=ref,data=out))
def main(phase):
    refs=read(Z/phase/'events.json')['refs'];t=time.perf_counter()
    with ProcessPoolExecutor(4,initializer=init) as pool:
        out=[]
        for i,r in enumerate(pool.map(chunk,[(phase,i,r) for i,r in enumerate(refs)]),1):
            out.append(r)
            if i==1 or i%50==0:print(phase,i,round(time.perf_counter()-t,1),free(),flush=True)
    print(put(Z/phase/'facts.json',dict(refs=out,wall=time.perf_counter()-t)),flush=True)
if __name__=='__main__':
    for phase in sys.argv[1:]:main(phase)
