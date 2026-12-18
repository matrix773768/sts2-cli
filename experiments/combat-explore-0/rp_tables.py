"""Denominators by fight, ancestor, legal physical step and actual O96 search root."""
from cards import *
from itertools import combinations
import gc
LABEL={'P0':'P0',W:'W','train':'train'}
BOOLEANS='carry opening hand draw normal extra_draw generated auto manual_event legal manual check rise changed hit hit_after_rise hit_later_step follow_attack draw_action post_C visible_C'.split()
def add(pool,k,a,s):
    n,ids=pool[k]
    for key,val in a.items():
        n[key]+=val
        if key in ('carry','hand','legal','manual','hit_after_rise','post_C','roots','dual','decided','omit','rise','both','both_legal','both_used') and val:ids[key].add(s)
def entry0():
    return Counter(),defaultdict(set)
def keys(c,g):
    k,l,t=c
    return [('card',k,l,g),('card',k,'*','*')]+[('mechanism',q,'*','*') for q in groups(c)]
def merged(xs):
    legal=[r['first_legal'] for r in xs if r['first_legal']!=None]
    plays=[r['first_play'] for r in xs if r['first_play']!=None]
    row={k:max(x[k] for x in xs) for k in BOOLEANS}
    row.update(first=int(bool(plays) and min(plays)==min(legal)),delayed=int(bool(plays) and min(plays)>min(legal)),
        abandoned=int(bool(legal) and not plays),legal_steps=sum(x['legal_steps'] for x in xs),
        plays=sum(x['plays'] for x in xs),C_n=sum(x['C_n'] for x in xs),
        from_deck_hand=row['carry']*row['hand'],from_deck_legal=row['carry']*row['legal'],
        from_deck_manual=row['carry']*row['manual'],from_deck_post=row['carry']*row['post_C'],
        not_carried_manual=(1-row['carry'])*row['manual'],auto_only=row['auto']*(1-row['manual']),
        no_later_state=row['manual']-row['check'])
    return row
def stats(refs,opps):
    census=defaultdict(entry0);choices=defaultdict(entry0);synergy=defaultdict(entry0)
    counts=Counter();gaps=Counter();extras=Counter();anc=defaultdict(set);meta={};links=Counter()
    for ref in refs:
        for f in fast(ref)['data']:
            n=LABEL[f['policy']];g=f['room'];s=f['seed'];counts[n,g]+=1;counts[n,'*']+=1
            anc[n,g].add(s);anc[n,'*'].add(s);counts[n,'C']+=f['C'];counts[n,'steps']+=f['steps']
            extras.update(f['events_only']);gs=defaultdict(list)
            for x in f['cards']:
                c=x['id'],x['lv'],x['ty'];meta[x['id']]=x['ty']
                for key in keys(c,g):gs[key].append(x)
                if x['manual'] and not x['manual_event']:gaps[n,'manual_no_start']+=1
                if x['manual_event'] and not x['manual']:gaps[n,'start_no_manual']+=1
            carried={}
            for k,xs in gs.items():
                r=merged(xs)
                add(census,(n,*k),r,s)
                if k[0]=='card' and k[2]=='*' and r['carry']:carried[k[1]]=r
            for k,h in combinations(sorted(carried),2):
                if meta[k]!='Power' and meta[h]!='Power':continue
                a=carried[k];b=carried[h]
                add(synergy,(n,k,h),dict(both=1,both_hand=a['hand']*b['hand'],both_legal=a['legal']*b['legal'],
                    both_used=a['manual']*b['manual'],both_post=a['post_C']*b['post_C']),s)
            if n=='train':continue
            o=opps[f['j']];assert s==o['seed'];cs={(x['id'],x['lv']):x for x in f['cards']}
            for r in o['opportunities'][f['policy']]:
                c=r['card'];k,l,_=c;dual=r['dual'];dec=dual and r['deploy']!=None
                if not r['legal']:
                    if not r['appears'] and not r['barrier']:continue
                    for key in keys(c,g):add(choices,(n,*key),dict(later_only=1,later_option=int(r['option'])),s)
                    continue
                x=cs[k,l];first=r['step']==x['first_legal'];played=x['manual']
                data=dict(roots=1,bar=r['barrier'],seen=(r['barrier'] or r['appears']),shown=r['appears'],
                     eligible=r['option'],without=r['other'],scored=r['scored'],dual=dual,decided=dec,
                     none_seen=(not r['appears'] and not r['barrier']),bar_no_menu=(r['barrier'] and not r['appears']),
                     ineligible=(r['appears'] and not r['option']),one_sided=(r['option'] and not dual),
                     dual_actor=dual and not dec,top_use=dual and bool(r['top_use']),actor=r['actor'],B=r['applied']!=None,
                     B_quote=r['quote']!=None,B_take=bool(r['applied']),immediate=r['first'],window_use=r['used'],
                     choose=dec and r['used'],omit=dec and not r['used'],top_diff=dec and r['top']!=r['deploy'],
                     first_root=first,first_decided=first and dec,first_decided_use=first and dec and r['used'],
                     first_decided_delay=first and dec and not r['used'] and played,
                     first_decided_never=first and dec and not r['used'] and not played,
                     first_act=first and r['first'],first_defer=first and not r['first'] and played,first_never=first and not played)
                for key in keys(c,g):add(choices,(n,*key),data,s)
    def flat(source):
        for (n,unit,k,lv,g),(counts0,ids) in sorted(source.items(),key=lambda x:str(x[0])):
            yield dict(policy=n,unit=unit,id=k,lv=lv,room=g,fights=counts[n,g],ancestors=len(anc[n,g]),
                **counts0,**{x+'_anc':len(ids[x]) for x in ('carry','hand','legal','manual','rise','hit_after_rise','post_C') if x in counts0},
                **{x+'_anc':len(ids[x]) for x in ('roots','dual','decided','omit') if source is choices})
    co=[]
    for (n,k,h),(c,ids) in sorted(synergy.items()):
        if c['both']>=(25 if n=='train' else 3):
            co.append(dict(policy=n,a=k,b=h,**c,**{x+'_anc':len(ids[x]) for x in ('both','both_legal','both_used')}))
    facts=list(flat(census));decisions=list(flat(choices))
    for q in facts:
        k=q['id'];card=q['unit']=='card'
        q.update(type=meta.get(k),strength=STR.get(k),active_draw=k in DRAW if card else None,hook=k in HOOK if card else None)
        # A missing hook is not evidence of zero.
        for field in ('hit','hit_after_rise','hit_later_step','hit_after_rise_anc'):
            if k not in HOOK:q[field]=None
        if k not in DRAW and k!='draw':q['draw_action']=None
        if k not in STR and k!='strength':q['follow_attack']=None
        if (card and meta[k]!='Power' and k not in STR) or k in ('control','draw'):
            for field in ('rise','changed','visible_C','rise_anc'):q[field]=None
    for q in decisions:
        if 'roots' in q:assert q['roots']==sum(q[k] for k in ('none_seen','bar_no_menu','ineligible','one_sided','dual_actor','decided'))
    totals=[dict(policy=n,fights=counts[n,'*'],Elite=counts[n,'Elite'],Boss=counts[n,'Boss'],ancestors=len(anc[n,'*']),
           C=counts[n,'C'],steps=counts[n,'steps'],manual_no_start=gaps[n,'manual_no_start'],start_no_manual=gaps[n,'start_no_manual'])
        for n in ['train','P0','W']]
    return dict(facts=facts,decisions=decisions,co=co,totals=totals,untyped=dict(extras))
def main():
    safe(True);gc.disable()
    refs=sum([read(Z/p/'facts.json')['refs'] for p in ('train','main')],[])
    o=fast(read(Z/'main/allocation.json')['opportunities'])
    data=stats(refs,{r['j']:r for r in o})
    print(data['totals'],flush=True)
    for k,file in [('facts','coverage'),('decisions','opportunities'),('co','partners'),('totals','population')]:
        table(file+'.csv',data[k])
    print(put(Z/'audit.json',dict(unknown=data['untyped'],source=refs,program=sha(Path(__file__)))))
if __name__=='__main__':main()
