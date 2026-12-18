"""Two directed contrasts. An ancestor's whole opportunity vector gets the same bootstrap multiplicity."""
from rp_tables import *
import math
import numpy as np
from statistics import mean
def pct(x,n):
    return 100*x/n if n else None
def ci(x,n):
    if not n:return [None,None]
    a=1.959963984540054;p=x/n
    h=a*math.sqrt((p*(1-p)+a*a/(4*n))/n)
    return [100*max(0,(p+a*a/(2*n)+z*h)/(1+a*a/n)) for z in (-1,1)]
def groups(v):
    return [[q for q in v if bool(q['mate'])==m] for m in (False,True)]
def probability(tag,k,observations,seed):
    out=dict(scope=tag,target=k);vec=defaultdict(lambda:[0,0,0,0])
    for x in observations:
        j=2*int(bool(x['mate']));id=x['id'];vec[id][j]+=1;vec[id][j+1]+=x['taken']
    totals=list(map(sum,zip(*vec.values()))) if vec else [0]*4
    out['clusters']=len(vec)
    for m,g in zip(('no','yes'),groups(observations)):
        ids=set(q['id'] for q in g);n=len(g);x=sum(q['taken'] for q in g)
        lo,hi=ci(x,n) if len(ids)==n else (None,None)
        out.update({m+'_'+name:v for name,v in [('n',n),('x',x),('ancestors',len(ids)),('pct',pct(x,n)),('wilson_lb',lo),('wilson_ub',hi)]})
    diff=lb=ub=None;valid=0
    if totals[0] and totals[2]:
        diff=out['yes_pct']-out['no_pct']
        hist=Counter(map(tuple,vec.values()))
        # Multinomial collapse is exact for the empirical distribution of cluster sums.
        weights=np.random.default_rng(seed).multinomial(len(vec),np.array(list(hist.values()))/len(vec),size=10000)
        n0,x0,n1,x1=(weights@np.array(list(hist))).T
        use=(n0>0)&(n1>0);valid=int(sum(use))
        lb,ub=np.quantile((x1[use]/n1[use]-x0[use]/n0[use])*100,[.025,.975])
    return dict(**out,diff_pp=diff,low_pp=lb,high_pp=ub,nonempty=valid)
def strata(k,obs):
    lines=[];standard=[]
    for features in [('act',),('half',),('real_room',),('band',),('rival',),('act','real_room'),('act','half','real_room','band','rival')]:
        strata=defaultdict(list)
        for row in obs:strata[tuple(str(row[name]) for name in features)].append(row)
        matched=[];label='+'.join(features)
        for levels,rs in sorted(strata.items()):
            g0,g1=groups(rs);a,b=len(g0),len(g1);x=sum(r['taken'] for r in g0);y=sum(r['taken'] for r in g1)
            ok=min(a,b)>=5
            lines.append(dict(target=k,by=label,level='+'.join(levels),no_n=a,no_x=x,yes_n=b,yes_x=y,no_pct=pct(x,a),yes_pct=pct(y,b),support=int(ok)))
            if ok:matched.append((a,x,b,y))
        mass=sum(b for a,x,b,y in matched);used=sum(a for a,x,b,y in matched)
        g0,g1=groups(obs);support=pct(mass,len(g1))
        sufficient=len(features)>1 and support>=70
        before=pct(sum(b*x/a for a,x,b,y in matched),mass) if sufficient else None
        after=pct(sum(y for a,x,b,y in matched),mass) if sufficient else None
        standard.append(dict(target=k,by=label,total_strata=len(strata),supported=len(matched),no_overlap=used,
           no_total=len(g0),yes_overlap=mass,yes_total=len(g1),yes_coverage=support,no_std=before,yes_std=after,diff_pp=after-before if sufficient else None))
    return lines,standard
def main():
    safe(True);conditions=[];supp=[];std=[];gaps=[];winning=[];choices=[];store=[];follow=[];event=Counter();counts=Counter()
    flagged={x['id'] for x in csvfile('legacy_issues.csv')}
    scopes=['primary','first_by_hold','all','first_with_aux','all_with_aux','shop_first','shop_first_by_hold','shop_entry','shop_legal','primary_never','primary_clean','primary_no_pilot']
    pilot=set(anon(s) for s in obj(Z/'register.json.gz')['pilot'])
    data=defaultdict(list)
    for rec in histories():
        if rec['status'] not in FULL:continue
        seen=set();uid=rec['id'];h=rec['changes'];o=rec['offers']
        for v in o:
            k=v['target']
            if v['source']=='shop':
                j=AB.index(k);leg=v['legal']
                store.append(dict(id=uid,target=k,initial=int(entry(v)),later=int(leg and not entry(v)),never=int(not leg),
                    initially_bought=int(entry(v) and v['taken']),later_bought=int(not entry(v) and v['taken']),
                    sale=v['discount'],changed_price=int(len({q[1] for q in v['quotes']})>1),
                    resource_short=int(all(q[2]<q[1] for q in v['quotes'])),changed_mate=int(v['decision_mate']!=v['mate']),
                    purchase_delta=int(v['taken'] and v['choice']!=v['t']),restock=int(v['t']!=v['visit']['open'])))
            if not eligible(v):continue
            row=dict(v,half=half(v['act'],v['floor']),band=hpband(v['hp'],v['max']))
            def put_obs(tag,first=False,condition=False):
                identity=tag,k,bool(row['mate']) if condition else None
                if not first or identity not in seen:
                    data[k,tag].append(row)
                    if tag=='all':choices.append([uid,k,int(bool(v['mate'])),v['taken'],int(('primary',k,None) not in seen),v['t']])
                    seen.add(identity)
            if v['source']=='standard':
                put_obs('all');put_obs('primary',True);put_obs('first_by_hold',True,True)
                if not v['prior']:put_obs('primary_never',True)
                if uid not in flagged:put_obs('primary_clean',True)
                if uid not in pilot:put_obs('primary_no_pilot',True)
            if v['source'] in ('standard','aux'):
                put_obs('first_with_aux',True);put_obs('all_with_aux')
            if v['source']=='shop':
                if entry(v):
                    put_obs('shop_first',True);put_obs('shop_first_by_hold',True,True);put_obs('shop_entry')
                row=dict(row,mate=v['legal_mate']);put_obs('shop_legal')
        if not h:continue
        first=h[0]
        for k,other in (AB,AB[::-1]):
            if first['add']!=[k]:continue
            for scope in ('all_named','standard','shop'):
                later=[v for v in o if v['target']==other and v['t']>first['t'] and (scope=='all_named' or v['source']==scope)]
                while_active=[v for v in later if v['with_at']!=None]
                held_seen=[v for v in later if v['mate'] and not v['own']]
                first_joint=next((v['t'] for v in h if all(v['after'])),float('inf'))
                follow.append(dict(id=uid,first=k,scope=scope,seen=int(bool(later)),held_seen=int(bool(held_seen)),
                     legal=int(bool(while_active)),legal_before_pair=int(any(v['with_at']<=first_joint for v in while_active)),
                     got=int(any(v['taken'] for v in while_active)),
                     got_first_pair=int(any(v['taken'] and v['choice']==first_joint for v in while_active)),
                     paired=int(math.isfinite(first_joint)),no_pair_no_held_view=int(not math.isfinite(first_joint) and not held_seen),
                     no_pair_no_legal=int(not math.isfinite(first_joint) and not while_active)))
    assert sorted(choices)==sorted(obj(Z/'recount.json.gz')['choices'])
    seed=read(Z/'scale.json')['bootstrap']
    for k in AB:
        for tag in scopes:
            obs=data[k,tag]
            conditions.append(probability(tag,k,obs,seed))
            if tag=='primary':
                s,sw=strata(k,obs);supp+=s;std+=sw
            if tag in ('primary','first_by_hold','all'):
                for m,g in enumerate(groups(obs)):
                    losers=[v for v in g if not v['taken']]
                    margins=[q['score_gap'] for q in losers]
                    assert len(margins)==len(losers) and min(margins)>=0
                    gaps.append(dict(scope=tag,target=k,held=m,n=len(g),lost=len(losers),skip=sum(x['chosen']=='skip' for x in losers),
                        mean=mean(margins),q25=np.quantile(margins,.25),median=median(margins),q75=np.quantile(margins,.75),
                        le_001=sum(v<=.001 for v in margins),le_01=sum(v<=.01 for v in margins)))
                    for name,n in Counter(q['chosen'] for q in losers).most_common():
                        winning.append(dict(scope=tag,target=k,held=m,beat=name,n=n))
    print([r for r in conditions if r['scope']=='primary'],std[-1],flush=True)
    table('condition.csv',conditions);table('strata.csv',supp);table('support.csv',std)
    table('gaps.csv',gaps);table('winners.csv',winning)
    table('shop.csv',grouped(store,['target'],[k for k in store[0] if k not in ('target','id')]))
    table('after_gain.csv',grouped(follow,['first','scope'],list(follow[0])[3:]))
if __name__=='__main__':main()
