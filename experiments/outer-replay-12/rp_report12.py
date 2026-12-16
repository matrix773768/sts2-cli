"""Main panel, matched endpoints, stratum attrition and descriptive reliability. No model fitting."""
from domain12 import *
from rp_table12 import *
from rp_pool12 import PLAN,RULE
from rp_recover12 import roster,find
from rp_native12 import done,files
from rp_second12 import dest
from stats12 import summarize,select,readout,order_score,interval,joint,triple
from statistics import fmean
import reference12
CARD='Mix-Card'
PR=JOB/'model/predictions.json.gz'
def raw_panel(g):
    # Only full question-folds. Missing proofs have no death or damage labels.
    ix=fast(done(g));aux=fast(dest(g))
    assert aux['source']==pin(done(g))
    lock=fast(open_pin(ix['lock']))
    assert lock['info']['predictions']==pin(PR)
    res={};failed=[]
    extent=4 if len(g)==1 else 64
    for t,r,side in zip(lock['tasks'],ix['refs'],aux['results'],strict=True):
        a=res.setdefault((t['id'],t['enemy']),np.full((extent,8,2),np.nan))
        assert t['n']==8
        x=fast(open_pin(r))
        if side[0] is None:
            assert r['path'].endswith('.missing')
            failed.append(dict(phase=g,id=t['id'],enemy=t['enemy'],n=x['n'],reason=x['reason']))
            continue
        assert x['t']==t
        for z,v in zip(x['rows'],side[0],strict=True):
            j=0
            for i in t['moves'][z['a']]:j=j*4+i
            assert np.isnan(a[j,z['k']]).all()
            a[j,z['k']]=[z['net'],1-z['won']]
            assert v==a[j,z['k']].tolist()
    return res,failed
def pack():
    draws=fast(PR)['main']['rows']
    methods=list(draws[0]['hp'])
    data={};missing=[]
    for g in ('A','B'):
        data[g],m=raw_panel(g)
        missing.extend(m)
    stacks=[];opts=[];picked=[];manifest=[];obs=[]
    for row in draws:
        q=row['question'];u=find(q['id'])
        values=np.array([[data[g][q['id'],e] for e in q['enemies']] for g in 'AB'])
        assert q['digest']==sig(u)
        stacks.append(values)
        opts.append([row['hp'][m] for m in methods])
        picked.append([row['options'][m]['common'] for m in methods])
        assert all(select(row['hp'][m])==row['options'][m] for m in methods)
        manifest.append(dict(seed=q['seed'],slot=q['window'],floor=q['floor'],act=q['act'],region=q['region'],
              key=q['id'],enemies=q['enemies'],history=q['history'],offers=u['keys']['offers'],
              deck=u['keys']['deck'],build=u['keys']['build'],size=len(u['keys']['names']),
              input=u['keys']['input'],public=u['keys']['public'],context=u['keys']['context'],decoded=np.isfinite(values).all()))
    labels=np.stack(stacks)
    seeds=fast(PLAN)['order']['held'][:read(RULE)['count']['held']]
    subjects=fast(roster('held'))['meta']
    assert sorted(s['seed'] for s in subjects)==sorted(seeds)
    complete=all(fast(done(g))['complete'] for g in 'AB')
    out=dict(models=np.array(methods),predicted=np.array(opts),net=labels[...,0],dead=labels[...,1],selection=np.array(picked),
             assigned=np.array(seeds),executed=np.array(complete),**{k:np.array([m[k] for m in manifest]) for k in ('slot','act','history')},
             world=np.array([m['seed'] for m in manifest]))
    array('panel.npz',out)
    emit('questions.json.gz',dict(items=manifest,options=[q['options'] for q in draws],missing=missing))
    response=reference12.primary(out)
    emit('primary.json',response)
    failed=set(response['partial'])
    lookup=defaultdict(list)
    for a in manifest:lookup[a['seed']].append(a)
    attr=[]
    for s in sorted(subjects,key=lambda t:t['pos']):
        m=lookup[s['seed']]
        assert len(m)==s['accepted']
        reachable=(s['reached'] or 0)>=s['assigned']
        row=dict(seed=s['seed'],pos=s['pos'],assigned=s['assigned'],technical=s['technical'],reached=reachable,
              floor=s['floor'],end=s['terminal'],early_candidates=s['possible'][0],late_candidates=s['possible'][1],
              attempts=s['tries'],items=len(m),partial=s['seed'] in failed,paired=bool(m and s['seed'] not in failed))
        for slot,label in enumerate(('early','late')):
            seen=[q for q in m if q['slot']==slot]
            assert len(seen)<=1
            row[label]=('technical' if s['technical'] else 'not_reached' if not reachable else
                'died_before_window' if s['floor']<s['intervals'][slot][0] and s['terminal']=='Death' else
                'native_rejection' if not seen and s['possible'][slot] else 'no_menu' if not seen else
                'missing' if not seen[0]['decoded'] else 'original_skip' if seen[0]['history']==3 else 'original_card')
        attr.append(row)
    table('denominators.csv',attr)
    return draws,manifest,out,response
def pairset(draws,tags,x):
    result=[];actions=[]
    for j,(row,q) in enumerate(zip(draws,tags,strict=True)):
        if not q['decoded']:continue
        d=readout(x['net'][j],x['dead'][j],row['options'],q['history'])
        c=row['options'][CARD]['common'];v=row['options']['V7']['common']
        a=(d['V7']-d[CARD])*np.array([1,-1])
        actions.append(dict(seed=q['seed'],slot=q['slot'],act=q['act'],floor=q['floor'],enemies=q['enemies'],
           menu=q['offers'],history=q['history'],v7=v,mix=c,changed=sum(i!=k for i,k in zip(c,v))/3,
           switch_skip=sum((i==3)!=(k==3) for i,k in zip(c,v))/3,
           to_skip=sum(i==3 and k!=3 for i,k in zip(c,v))/3,
           hp=float(a[:,0].mean()),fold_A=a[0,0],fold_B=a[1,0],dead_pp=float(a[:,1].mean())))
        result.append((j,q['seed'],d))
    return result,actions
def summarize_main(terms,eligible,executed=True):
    source=[(s,x) for j,s,x in terms if s in eligible]
    prev=source[0][1]
    methods=[m for m in prev if '-' not in m or not m.endswith(('-separate','-ensemble'))]
    methods=[m for m in methods if '#' not in m]
    def contrast(a,b):
        v=summarize(source,a,b,executed)
        row=dict(candidate=a,control=b,n=v['n'],questions=v['observations'],control_hp=v['control_mean'][0],
            candidate_hp=v['candidate_mean'][0],hp=v['effect'][0],low=v['ci'][0][0],high=v['ci'][1][0],
            fold_A=v['fold'][0][0],fold_B=v['fold'][1][0],candidate_dead=v['candidate_mean'][1],
            control_dead=v['control_mean'][1],dead_pp=v['effect'][1],death_low=v['ci'][0][1],death_high=v['ci'][1][1],
            better=v['wins'],same=v['ties'],worse=v['losses'],min_loo=v['min_loo'],max_loo=v['max_loo'],confirmed=v['passed'])
        return row
    primary=contrast(CARD,'V7')
    table1=[primary]
    for m in methods:
        if m not in ('V7',CARD):table1.append(contrast(CARD,m))
        if m not in (CARD,'V7','random','skip'):table1.append(contrast(m,'V7'))
    for suf in ['#0','#1','#2','-separate','-ensemble']:
        table1.append(contrast(CARD+suf,'V7'+suf))
        for m in methods:
            if m+suf in prev and m not in (CARD,'V7'):table1.append(contrast(CARD+suf,m+suf))
    table('effects.csv',table1)
    return primary
def strata(terms,tags,paired,exposure):
    result=[];keep=set(paired)
    sub=defaultdict(list)
    for j,s,u in terms:
        q=tags[j]
        if s not in keep:continue
        main=exposure[q['key']]
        for field in ('input','public','context','deck','build','rare','unseen','novel_pair','offered_novel','menu_novel'):
            sub[field,str(int(main[field]))].append((s,u))
        for field in ('act','slot','region'):sub[field,str(q[field])].append((s,u))
        sub['stage',f"{q['act']}/{q['slot']}"].append((s,u))
    sub['sensitivity','all available slots']=[(s,u) for _,s,u in terms]
    ranked=sorted(keep,key=lambda s:(-abs(fmean(paired[s])),s))
    for k in [1,3,5]:
        sub['drop_extreme',str(k)]=[(s,u) for _,s,u in terms if s in ranked[k:]]
    for (label,stratum),v in sub.items():
        if not v:continue
        z=summarize(v)
        result.append(dict(label=label,stratum=stratum,worlds=z['n'],questions=len(v),hp=z['effect'][0],
                           low=z['ci'][0][0],high=z['ci'][1][0],foldA=z['fold'][0][0],foldB=z['fold'][1][0],death=z['effect'][1]))
    table('sensitivity.csv',result)
def bosses(out,tags,keep):
    details=[];history={}
    for j,q in enumerate(tags):
        if q['seed'] not in keep:continue
        d=out['dead'][j,:,1];y=out['net'][j,:,1].mean(-1)
        assert d.shape==(2,4,8)
        z=dict(seed=q['seed'],act=q['act'],slot=q['slot'],boss=q['enemies'][1],all_dead=bool(d.all()),
          flat=bool((np.ptp(y.mean(0))==0)),three_flat=bool(np.ptp(y.mean(0)[:3])==0),
          cards=order_score(*y),skip=order_score(*y,True),span=float(np.ptp(y.mean(0))),
          card_span=float(np.ptp(y.mean(0)[:3])),fold_span=float(np.ptp(y,axis=1).mean()))
        details.append(z);history[q['seed'],q['slot']]=z
    table('boss.csv',details)
    rows=[];transitions=[]
    for act in (1,2):
        for slot in (0,1):
            for match in (False,True):
                subset=[b for b in details if b['act']==act and b['slot']==slot and (not match or (b['seed'],1-slot) in history)]
                if not subset:continue
                keys=['all_dead','flat','three_flat','cards','skip','span','card_span','fold_span']
                obs=np.array([[q[k] for k in keys] for q in sorted(subset,key=lambda q:q['seed'])])
                ci=interval(obs)
                rows.append(dict(act=act,slot=slot,both=match,n=len(obs),**dict(zip(keys,obs.mean(0).tolist())),
                    ci={k:ci[:,j].tolist() for j,k in enumerate(keys)}))
        for b in details:
            if b['act']!=act or b['slot'] or (b['seed'],1) not in history:continue
            c=history[b['seed'],1]
            assert b['boss']==c['boss']
            transitions.append(dict(act=act,seed=b['seed'],boss=c['boss'],early_dead=b['all_dead'],late_dead=c['all_dead'],
               delta_cards=c['cards']-b['cards'],delta_skip=c['skip']-b['skip'],delta_span=c['span']-b['span']))
    table('boss_transitions.csv',transitions)
    emit('boss_summary.json',rows)
def main():
    gate(0,False)
    z,m,x,ref=pack()
    terms,actions=pairset(z,m,x)
    paired={int(k):v for k,v in ref['worlds'].items()}
    r=summarize_main(terms,paired,ref['passes'] or x['executed'].item())
    np.testing.assert_allclose([r['hp'],r['low'],r['high'],r['fold_A'],r['fold_B'],r['dead_pp'],r['death_low'],r['death_high']],
        [ref['hp'],*ref['interval'],*ref['fold'],ref['mortality_pp'],*ref['death_interval']],rtol=0,atol=1e-11)
    assert r['confirmed']==ref['passes']
    for a in actions:a['paired']=a['seed'] in paired
    table('actions.csv',actions)
    worlds=[]
    for s,effects in paired.items():
        items=[v for v in actions if v['seed']==s]
        worlds.append(dict(seed=s,act=items[0]['act'],slots=len(items),fold_A=effects[0],fold_B=effects[1],
            **{k:fmean(v[k] for v in items) for k in ['hp','dead_pp','changed','switch_skip','to_skip']}))
    table('paired_worlds.csv',worlds)
    print('main',r,flush=True)
    from rp_support12 import support
    exposure=support(m)
    strata(terms,m,paired,exposure)
    bosses(x,m,set(paired))
if __name__=='__main__':main()
