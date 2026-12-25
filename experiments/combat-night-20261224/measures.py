"""Primary common-root analyses. Public candidate identity is the complete native trace AND stop type."""
from nbase import *
from ncp import csvtext
import math,statistics as st
ROOT=T/'roots'
def data(tag):
    d=ROOT/tag;done=read(d/'done.gz');lock=read(d/'lock.json')
    assert done['lock']==fh(d/'lock.json') and lock['roster']==fh(d/'roster.gz')
    rows=read(d/'roster.gz')
    assert lock['size']==len(rows)==len(done['files'])
    for i,r in enumerate(rows):
        f=d/'items'/f'{i//128:04d}'/f'{i}.gz'
        assert fh(f)==done['files'][str(i)][0]
        q=read(f);assert q['id']==i and q['ticket']==sig(r)
        assert q['force'] is None or set(q['data'])==set(lock['order']) and {o['position']for o in q['data'].values()}=={sig(q['pub'])}
        yield r,q
def paths(d):
    return {(tuple(x[0]),x[1]):x for x in d['outcomes']}
def wins(d):
    return {k:v for k,v in d.items() if k[1]=='win'}
def cmp(o):
    return {(tuple(q[0]),q[1]) for q in o['reveals']}
def main(d):
    if d['chosen'] is None:return None
    q=d['outcomes'][d['chosen']]
    return tuple(q[0]),q[1]
def stats(d):
    z=d['stats'];b=d['bill'];q=d['light']
    # Count physical core transitions separately. 'paid' tracks policy quote components, not combat ticks.
    return dict(cost=b['strategy'],proposal=b['proposal'],cycles=b['cycles'],wall=b['wall'],gen=b['genwall'],steps=z['steps'],
       native=z['steps'],light=q.get('steps',0),crows=b['crows'],calls=b['calls'],bq=b['b'],cq=b['c'],more=b['more'],
       observed=int(d['scope']=='used'),fallback=int(d['scope']!='used'),reordered=int(q.get('changed',0)>0),
       proposal_ns=q.get('setup_ns',0)+q.get('route_ns',0),truncated=q.get('truncated',0),
       proposed=q.get('sent',0),matched=q.get('matched',0),empty=int(not d['outcomes']),invalid=z['invalid'],
       n_end=len(d['outcomes']),n_reveal=len(d['reveals']),saturated=int(z['budget_frontiers']>0))
def profile(p,w,d):
    wp=paths(w);pp=paths(p);np=paths(d)
    target=main(w);tier=target[1] if target else '-'
    miss=target is not None and target not in pp
    hit=target in np;pure={k for k,v in np.items()if v[5]}
    q=stats(d)
    plan=p['group'];position=plan.get('pending')
    q.update(roots=1,target=int(target is not None),hit=int(hit),first=int(target is not None and any(key[0][0]==target[0][0] for key in np)),
         target_kind=tier,exclusive=int(miss),found=int(miss and hit),had=int(target in pp),lost=int(target in pp and not hit),
         pure_hit=int(target in pure),pure_exclusive=int(miss and target in pure),lead_agree=int(d['lead']==w['lead']),
         deployed=int(target is not None and target==main(d)),prop_different=int(main(d)!=main(p) or d['lead']!=p['lead']),
         committed=int(bool(main(d))),same_first_only=int(miss and not hit and any(key[0][0]==target[0][0] for key in np)),
         target_step=np[target][6] if hit else None,n_common=len(np.keys() & wp.keys()),n_new=len(np.keys()-wp.keys()),
         n_p_dropped=len(pp.keys()-np.keys()),scope=d['scope'],oldroot=plan['turn'],enemies=plan['enemies'],pots=plan['potions'],
         nref=len(wp),cost_open=int(p['stats']['budget_frontiers']>0),chose_conserve=int(d['tie']is not None))
    a=wins(wp);x=wins(np)
    delta=x.keys()-a.keys()
    q.update(w_win=int(bool(a)),win=int(bool(x)),present_win=len(x),new_win=len(delta),gain_win=int(bool(x)and not a),
        lose_win=int(bool(a)and not x),had_p_win=int(bool(wins(pp))),drop_p_win=int(bool(wins(pp))and not x),
        pure_win=int(bool(x.keys()&pure)),max_hp=max((v[3]for v in x.values()),default=0),ref_hp=max((v[3]for v in a.values()),default=0),
        pfree= int(any(v[7]==0 for v in x.values())) if x and all(v[7] is not None for v in x.values())else None,
        first_win=min((v[6]for v in x.values()if v[6] is not None),default=None))
    q['better_win']=int(q['max_hp']>q['ref_hp'] and bool(a));q['worse_win']=int(q['max_hp']<q['ref_hp'] and bool(x))
    # W near set uses only recorded C values. Missing N paths/scores give no hit, never success.
    legal={k:z[2]for k,z in wp.items()if k[1]=='C' and z[2] is not None}
    alt={k:z[2]for k,z in np.items()if k[1]=='C' and z[2] is not None}
    high=max(legal.values(),default=None)
    close={k for k,v in legal.items()if v>=high-.5}
    q.update(has_c=int(bool(close)),near_size=len(close),near_cover=len(close&np.keys()),near_any=int(bool(close&np.keys())),
        near_frac=len(close&np.keys())/len(close) if close else None,pure_near=int(bool(close&pure)),
        band=int(bool(close and alt) and max(alt.values())>=high-.5),gap=high-max(alt.values()) if close and alt else None,
        unscored=int(bool(close) and not alt),new_better=int(bool(legal and alt) and max(alt.values())>high+.001),
        plus_new=int(any(v>=high-.5 and k not in wp for k,v in alt.items())) if close else 0)
    # Distinguish a deployed reveal-edge from matching a planned but UNCOMMITTED, longer route.
    reveal=cmp(w);got=cmp(d)
    one={k for k in reveal if len(k[0])==1 and k[0][0]==w['lead'] and not target}
    ref={(tuple(v[0]),v[1]) for v in w['reveals']if v[2]}
    q.update(exposed=int(bool(reveal)),paths=len(reveal),recalled=len(got&reveal),exposed_frac=len(got&reveal)/len(reveal)if reveal else None,
        only_lead=int(not target),bare=int(bool(one)),bare_keep=int(bool(one&got)),bare_same=int(bool(one&got)and d['lead']==w['lead']),
        ref_reveal=int(bool(ref)),ref_offer=int(bool(ref&got)),drawing=int(any(k[1]=='unknown_draw'for k in reveal)),
        random=int(any(k[1]=='mechanism_rng' for k in reveal)),extra_reveal=len(got-reveal))
    return q
def fronts(w,d):
    # Fixed public mechanism/resource signatures, comparing only pre-EndTurn points.
    # Numeric distance-to-phase and card-zone semantics are not certified, so never treat this as identity.
    rows=[]
    for threshold in (0,6,12,18):
        def points(o):
            result={}
            for v in o['outcomes']:
                pt=v[8]
                if v[1]!='C' or pt is None:continue
                hp,block,foe,key=pt
                if block>=threshold:result[key]=min(result.get(key,foe),foe)
            return result
        a=points(w);b=points(d);both=a.keys()&b.keys()
        if not a:continue
        gaps=[b[k]-a[k]for k in both]
        rows.append([threshold,len(a),len(both),sum(gaps),sum(max(0,t)for t in gaps),sum(t<=0 for t in gaps),len(b.keys()-a.keys())])
    return rows
def avg(seq):
    a=[x for x in seq if x is not None];return sum(a)/len(a)if a else None
def pct(seq,p):
    a=sorted(x for x in seq if x is not None);return a[math.ceil(len(a)*p)-1]if a else None
def combine(rows):
    q=Counter()
    for r in rows:
        q.update({k:n for k,n in r.items() if type(n)==int and k not in ['id','rank','first_win','target_step','pots','oldroot','enemies']})
    n=len(rows)
    y=dict(q)
    for a in ['gap','near_frac','exposed_frac','first_win','target_step']:
        y[a]=avg([r[a]for r in rows]);y[a+'_n']=sum(r[a] is not None for r in rows)
    for a,f in [('cost',1e-6),('proposal',1e-6),('cycles',1e-6),('gen',1e-6),('wall',1000)]:
        seq=[r[a]*f for r in rows]
        y[a+'_avg']=avg(seq);y[a+'_p50']=pct(seq,.50);y[a+'_p95']=pct(seq,.95)
    y['donors']=len({x['world']for x in rows})
    return y
def group(rows):
    out={'all':rows}
    for r in rows:
        keys=[r['cell'],'kind/'+r['target_kind'],'order/'+str(r['rank']), 'single'if r['enemies']<=1 else 'multi',
             'no_pot' if not r['pots'] else 'has_pot','p_horizon' if r['cost_open'] else 'p_closed',
             'branching' if r['paths']>=16 else 'few_reveals','last' if r['oldroot']>1 else 'first_turn']
        if r['scope']!='off':keys.append('domain/'+r['scope'])
        for k in keys:out.setdefault(k,[]).append(r)
    return {k:combine(v) for k,v in out.items()}
def audit(tag,label='main'):
    folder=ROOT/tag;order=read(folder/'lock.json')['order'];edges=defaultdict(list);scores=defaultdict(list)
    counts=Counter();skip=[];wsummary=[];front=defaultdict(Counter)
    assert {'P','W'}<=set(order)
    for row,b in data(tag):
        if b['force'] is None:skip.append(b['id']);continue
        items=b['data'];p,w=items['P'],items['W']
        assert not p['stats']['invalid'] and not w['stats']['invalid']
        for name in order:
            d=items[name]
            z=profile(p,w,d)
            z.update(world=row['master'],id=b['id'],cell=row['cell'],enc=row['enc'],rank=b['order'].index(name))
            scores[name].append(z)
            for t,n,m,g,positive,ok,plus in fronts(w,d):
                front[name,t].update(dict(roots=1,groups=n,visible=m,gap=g,shortfall=positive,no_worse=ok,extra=plus))
            if z['lose_win'] or z['gain_win'] or z['found'] or z['lost']or z['better_win'] or z['worse_win'] or z['drop_p_win']:
                edges[name].append([b['id'],row['cell'],row['enc'],z['found'],z['lost'],z['lose_win'],z['gain_win'],z['drop_p_win'],z['ref_hp'],z['max_hp']])
    combined={k:group(v)for k,v in scores.items()};p=combined['P']['all']
    summary=[]
    for name in order:
        q=combined[name]['all']
        assert q['hit']<=q['target'] and q['exclusive']==p['exclusive'] and q['lost']+q['hit']==q['had']+q['found']
        line=[tag,name,q['roots'],round(q['cost']/p['cost'],3),round(q['proposal']/p['proposal'],3)if p['proposal']else None,
              q['found'],q['exclusive'],q['lost'],q['hit'],q['target'],q['near_any'],q['has_c'],q['lose_win'],q['gain_win'],q['w_win'],
              round(q['steps']/q['roots'],1),round(q['crows']/q['roots'],1),q['prop_different']]
        summary.append(line);print(*line)
    dest=folder/label
    put(dest/'groups.gz',combined);put(dest/'roots.gz',scores);put(dest/'differences.gz',dict(edges))
    put(dest/'front.json',[[k,t,dict(v)]for (k,t),v in sorted(front.items())])
    put(dest/'summary.json',dict(skip=skip,body=summary,code=fh(Path(__file__)),manifest=fh(folder/'done.gz')))
if __name__=='__main__':audit(*sys.argv[1:])
