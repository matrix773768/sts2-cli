"""Exploratory strata. Static holdings are distinguished from events observed on F."""
from cohort3 import *
from collections import Counter
import re
def group(j,x):
    log=x['log'];b=log[0]['state'][0]
    cards={k['kind']for k in b['hand']+b['discard']+b['top']+b['bottom']+[u[0]for u in b['bag']]}
    kinds={'PommelStrike','ShrugItOff','BattleTrance','Offering'}
    flags=dict(head='Headbutt'in cards,draw=bool(cards&kinds),combo='Headbutt'in cards and bool(cards&kinds),
        growth=bool(cards&{'Inflame','DemonForm','RuptureCard','FightMe'}))
    hits=Counter();turns=set();active=0;spent=0;wave=0;top=0;surprises=[];moments={}
    for i,q in enumerate(log):
        d,m,_=q['state'];cmd=m[q['a']]
        if len([e for e in d['enemies']if e['hp']>0])>=2:turns.add(d['turn'])
        if i:
            old=log[i-1]['state'][0]
            if len(d['enemies'])>len(old['enemies']):wave+=1;moments.setdefault('wave',i)
            if len(d['exhaust'])>len(old['exhaust']):spent+=1;moments.setdefault('exhaust',i)
            if len(d['top'])>len(old['top']):top+=1;moments.setdefault('top',i)
        h=re.search(r'hand_idx: (\d+)',cmd)
        if h:
            name=d['hand'][int(h[1])]['kind']
            hits[name]+=1
            if name in kinds:active+=1;moments.setdefault('played_draw',i)
        if 'DrinkPotion'in cmd:moments.setdefault('drink',i)
        if q['work'][-1]>0:moments.setdefault('extend',i)
        ordered=sorted(v[2]for v in q['rank'])
        if len(ordered)>1 and not q['work'][-1]:surprises.append([ordered[1]-ordered[0],j,i])
    flags.update(active=active>0,exhaust=spent>0,drink='drink'in moments,wave=wave>0,multi=len(turns)>=2,pin=top>0)
    return dict(flags={k:int(v)for k,v in flags.items()},moments=moments,picks=hits,turns=sorted(turns),surprises=surprises)
def report():
    population=unpack()
    reviews=[];activity=[];full=[];ablation=[]
    for j,r in enumerate(population):
        p=get(W/f'trial/0-{j}-F.gz')
        y=p['result'];w=group(j,y);reviews.append(w)
        d=get(W/f'path/trial/{j}-F-trial.gz')
        stats=Counter(d['stats'])
        activity.append(dict(j=j,id=r['id'],cell=r['cell'],multi_steps=stats['multi'],**{k:stats[k]for k in 'moves contested forced candidates redraw edges leaves menus offers reuse renewal cut extra pins total rules joint menu other'.split()},
            action=y['moves_ns'],peak=y['peak'],**w['flags']))
        settlement={m:get(W/f'trial/0-{j}-{m}.gz')['result'] for m in arms}
        full.append(dict(j=j,**{k:t['settled']for k,t in settlement.items()}))
        for m in ['U','A','T','P']:
            v=settlement[m]
            first=next((i for i,(a,b)in enumerate(zip(y['tape'],v['tape']))if a!=b),-1)
            assert first>=0 or v['tape']==y['tape']
            s=y['log'][first]if first>=0 else None
            if first>=0 and m in ['U','A']:
                assert s['state']==v['log'][first]['state']
            ablation.append(dict(j=j,m=m,first=first,turn=s['turn']if s else -1,extra=s['work'][-1]if s else -1,delta=y['settled']-v['settled'],
               own=y['tape'][first]if s else -1,other=v['tape'][first]if s else -1,proposal=int(v['tape'][first]in [a[0]for a in s['rank']])if s else -1))
    record(W/'episodes.gz',reviews)
    table('ACTIVITY',activity);table('DIVERGE',ablation)
    groups=[]
    for k in reviews[0]['flags']:
        ids=[j for j,x in enumerate(activity)if x[k]]
        ex=next((f"{population[j]['id']}#{reviews[j]['moments'].get(dict(active='played_draw',pin='top').get(k,k),0)}"for j in ids),'')
        groups.append(dict(group=k,n=len(ids),donors=len({population[j]['donor']for j in ids}),sample=ex,
            **{m:st.mean(full[j]['F']-full[j][m]for j in ids)if ids else '' for m in ['T','U','A']}))
    table('SUBGROUPS',groups)
    times=[]
    for lane in 'FUA':
        for j in range(len(population)):
            for i in range(2):
                y=get(W/f'trial/{i}-{j}-{lane}.gz')['result']
                v=Counter()
                for q in y['log']:
                    for n,t in zip(['decision','simulation','forecast','menu'],q['time']):v[n]+=t
                    if q['work'][7]:v['refined_decision']+=q['time'][0]
                    v['extra_nodes']+=q['work'][7]
                times.append(dict(j=j,rep=i,m=lane,decision=v['decision'],rules=v['simulation'],offer=v['menu'],allocation=v['forecast'],
                    other=v['decision']-v['menu']-v['forecast']-v['simulation'],refined_inclusive=v['refined_decision'],extra=v['extra_nodes'],
                    restore=y['restore'],action=y['moves_ns'],transport=y['request']-y['restore']-y['online']))
    table('PARTS',times)
if __name__=='__main__':report()
