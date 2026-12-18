"""Read only. Attribute mechanism exposure to a trajectory, never to an unplayed branch."""
from entry1 import *
from trajectory import effects
import rp_features as ft
import math
def role(x,a):
    if a=='N':return x['source']=='natural' and x['kind'] in ('shared','pair_G','single_G','extra')
    return x['kind'] in ('shared','pair_'+a,'single_'+a)
def gap_group(v):
    if v['gap']==None:return v['channel'] if v['channel']!='full' else 'incomparable'
    return ('negative','[0,1)','[1,5)','[5,10)','[10,20)','20+')[sum(v['gap']>=u for u in (0,1,5,10,20))]
def enrich(r,lane,features,checks):
    assert r['status']=='FULL'
    x=load(r['packet']);tr=x['trace'];w=x['answer']['world']
    assert sig(tr)==r['trace']
    clock=[];plays=[];pp=defaultdict(set);post=defaultdict(set)
    for i,a in enumerate(tr['rows']):
        for k,t in enumerate(a['events']):
            if t=='C':clock.append([i,k])
            elif t.startswith(('manual ','auto ')):
                c=t.split()[1];plays.append([i,c])
                for tag in tags(c):pp[tag].update(range(len(clock),r['C']))
    assert r['clock']==clock and r['plays']==plays and r['C']==len(clock)
    ev=effects.track(tr,frozen_rules())
    assert sig(ev['events'])==sig(r['events'])
    directed=[];firsts=set()
    for v in r['actions']:
        firsts.add(v['step'])
        assert w['tape'][v['step']:v['after']+1]==v['path']!=v['normal']
        mark=min(v['step']+p[0] for p in v['cards'])
        assert all([v['step']+c[0],c[1]] in plays for c in v['cards'])
        direct={k for k,(i,j) in enumerate(clock) if i>=mark}
        directed.append(direct)
    assert len(directed)==len(firsts)
    legal={k for k,v in enumerate(r['mask']) if v!='-'}
    cases=[]
    for e in r['events']:
        if e['state']!='strict':continue
        tag=e['tag'];assert tag in ('exhaust','block')
        assert e['post']==[k for k,u in enumerate(clock) if u>e['at']]
        post[tag].update(e['post'])
        for k in e['post']:
            b=w['settled'][0]['cs'][k][1];deck=tr['root']['entry']['deck']
            m=ft.alternative(e['use'],b)
            if m:
                field,mut=m;delta=lane.compact_values([b,mut],deck)
                assert len(features)==2
                checks.append(dict(tag=tag,field=field,unit=r['unit'],k=k,visible=int(features[0]!=features[1]),
                    change=abs(float(delta[0]-delta[1])),licensed=int(k in legal)))
        for v in r['actions']:
            if e['at'][0]>=v['step'] and v['tag'].split('/')[0]==tag:
                cases.append((tag,e['use'],e['source'],e['at'][0],sorted(legal.intersection(e['post']))))
    ctrl=x['policy'];opps=[];reveal=0
    if ctrl:
        tested=set()
        for rec in ctrl['records']:
            for label in rec.get('attempt',[]):
                pair=(rec['t'],label);assert pair not in tested
                tested.add(pair)
            for tag in rec['keys']:opps.append((rec['step'],tag))
        assert [v['step'] for v in r['actions']]==ctrl['changes']
        for v in r['actions']:
            if v['channel']=='barrier' and v['after']+1<len(w['tape']):
                reveal+=int(any(t['step']==v['after']+1 for t in w['search_log']))
    r.update(offered=opps,opportunity=len(opps)>0,post=post,played=pp,directed=directed,licensed=legal,
        success=cases,reveal=reveal,until=ctrl and ctrl['restore'],first=next((i for i,l in enumerate(r['mask']) if l=='Y'),None))
def summarize(part):
    n=len(part);cost=sum(r['cpu']+r['cold'] for r in part)
    valid=[r for r in part if r['licensed']]
    changed=[r for r in part if r['actions']]
    explore=[r for r in part if r['explore']]
    def dist(rows):return len(set(r['h'] for r in rows))
    y=sum(r['mask'].count('Y') for r in part)
    usable=sum(len(r['licensed']) for r in part)
    d=dict(battles=n,entries=len({r['entry'] for r in part}),decks=dist(part),C=sum(r['C'] for r in part),usable=usable,
        with_C=len(valid),usable_decks=dist(valid),empty=n-len(valid),Y=y,B=usable-y,
        wins=sum(r['win'] for r in part),losses=sum(1-r['win'] for r in part),
        win_Y=sum(r['mask'].count('Y') for r in part if r['win']),loss_Y=sum(r['mask'].count('Y') for r in part if not r['win']),
        allowed=len(explore),opportunity=sum(r['opportunity'] for r in explore),trials=sum(r['tries'] for r in explore),
        fired=len(changed),unchanged=len(explore)-len(changed),early=sum(r['turn']<r['J'] for r in explore),
        miss_cost=sum(r['mask'].count('-') for r in explore if not r['actions']),
        decisions=sum(r['decisions'] for r in part),nested=sum(r['nested'] for r in part),
        fragments=sum(len(r['actions']) for r in changed),multi=sum(len(r['actions'])>=2 for r in changed),
        consecutive=sum(any(b['turn']==a['turn']+1 for a,b in zip(r['actions'],r['actions'][1:])) for r in changed),
        changed_post=sum(bool(r['directed'][0]) for r in changed),changed_suffix=sum(r['first']!=None for r in changed),
        changed_empty=sum(not r['licensed'] for r in changed),suffix=sum(r['mask'].count('Y') for r in changed),
        post_all=sum(len(r['directed'][0]) for r in changed),revealed=sum(r['reveal'] for r in changed),
        end_win=sum(r['turn']<=r['end'] and r['win']==1 for r in changed),
        end_loss=sum(r['turn']<=r['end'] and r['win']==0 for r in changed),
        shadow=sum(sum(v!='-' for v in r['shadow']) for r in part),
        production_s=sum(r['cpu'] for r in part),proof_s=sum(r['cold'] for r in part),cores=cost/3600)
    for tag in ['block','exhaust','both']:
        def matches(e):return e['state']=='strict' and (tag=='both' or e['tag']==tag)
        areas=[set(k for e in r['events'] if matches(e) for k in e['post']) for r in part]
        d.update({tag+'_'+k:v for k,v in dict(battles=sum(any(matches(e) for e in r['events']) for r in part),
          events=sum(sum(matches(e) for e in r['events']) for r in part),post=sum(map(len,areas)),
          legal=sum(len(u&r['licensed']) for u,r in zip(areas,part)),
          units=sum(bool(u&r['licensed']) for u,r in zip(areas,part))).items()})
    for k in ['usable_decks','usable','win_Y','loss_Y','both_legal']:
        d[k+'_per1000']=1000*d[k]/d['entries']
        d[k+'_per_core_h']=d[k]/d['cores']
    return d
