"""Real countdown tests. Select only by public encounter type, without handling particular donors."""
from proposals8 import *
from pairs8 import *
from scope8night import live
def select():
    order=cohort('dev',192)
    hits=[]
    for k,(i,j)in enumerate(order['2Boss']):
        req,e=sample('dev',i,j)
        if e['enc']=='THE_INSATIABLE_BOSS':hits.append(['2Boss',k,i,j])
    return hits
def race(tag,label,design):
    cfg=get(f'study/{design}/study.json')['arms'];off=cfg['U'];e=cfg['E']
    hits=select();info('race',len(hits),design)
    arms={'U':off,'E':e,'M':e|dict(sand=1),'C':e|dict(sand=2),'H':e|dict(sand=4),'B':e|dict(sand=3),
          'X':e|dict(sand=7),'Y':off|dict(sand=7),'J':e|dict(sand=15),'P':None}
    test(label,tag,len(hits),arms,subset=hits)
def analysis(label):
    base='study/'+label
    spec=get(base+'/study.json')
    outcomes=[];bycase=[];c=Counter()
    with closing(g.Probe('g3'))as probe:
        for _,j,i,u in spec['targets']:
            r=get(f'{base}/2Boss/{j:04}.gz')
            req,e=sample('dev',i,u)
            assert e['enc']==r['enc']=='THE_INSATIABLE_BOSS'
            results={}
            for a,v in r['arms'].items():
                assert 'gap'not in v
                results[a]=tip(v)
                f=probe(**req,init=True,actions=v['tape'])
                assert len(f)==len(v['tape'])+1 and f[-1]['settled']==v['settled']
                assert v['projection']==[g.sha(g.raw(x))for x in f]
                h=live(f)
                if 'mechanism'in v:assert h==v['mechanism']
                played=h['events'].get('played/FranticEscape',0)
                x=f[-2]['board']
                levels=[];inhand=0;playable=0;min_count=100
                for y in f[:-1]:
                    b=y['board']
                    s=max((dict(w['powers']).get('Sandpit',0)for w in b['enemies']),default=0)
                    if s>0:min_count=min(s,min_count)
                    have=[n for n,c in enumerate(b['hand'])if c['kind']=='FranticEscape']
                    ready=any(name.startswith('PlayCard { hand_idx: '+str(n)+',')for n in have for name in y['detail'])
                    if have:inhand+=1
                    if ready:playable+=1
                    levels.append(s)
                # The forced death at expiry occurs before an attack; separate the
                # observable signature from an exhaustive causal hook trace.
                ending=f[-2]['detail'][v['tape'][-1]]
                expired=not v['won']and levels[-1]==1 and ending=='EndTurn'
                bycase.append(dict(row=j,arm=a,donor=r['donor'],hp=v['settled'],won=int(v['won']),paid=v['paid'],drink=v['drink'],
                    plays=played,seen=inhand,legal=playable,minimum=min_count,final=levels[-1],last_turn=x['turn'],ending_hp=x['hp'],
                    expiry=int(expired),search_plays=sum(vv['s'].get('sand',[0])[0]for vv in v.get('rows',[])),
                    extension=sum(vv['s'].get('sand',[0,0])[1]for vv in v.get('rows',[])),ms=round(v['whole']/1e6,4)))
            outcomes.append((r['donor'],results))
    for a in spec['order']:
        vals=[r for r in bycase if r['arm']==a]
        summary=dict(arm=a,n=len(vals),wins=sum(r['won']for r in vals),hp=round(mean(r['hp']for r in vals),4),played=sum(r['plays']>0 for r in vals),
                total=sum(r['plays']for r in vals),expires=sum(r['expiry']for r in vals),mean_ms=round(mean(r['ms']for r in vals),2))
        print(*summary.values())
    rows=[]
    for a,b in [('M','E'),('C','E'),('H','E'),('B','E'),('X','E'),('Y','U'),('J','E'),('J','X'),('X','Y'),('X','P')]:
        res=combat([(d,v[a],v[b])for d,v in outcomes])
        rows.append(dict(arm=a,reference=b,**res))
        print(a,b,res['rescued'],res['lost'],res['hp'],res['hp_lo'],res['hp_hi'])
    publish(label.upper()+'_TACTIC.csv',bycase);publish(label.upper()+'_PAIRED.csv',rows)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
