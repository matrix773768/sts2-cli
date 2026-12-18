"""Root-weighted estimates. One independent ancestor per root within each panel."""
from cards import *
from statistics import fmean,stdev
from rp_census import target
from math import sqrt
def info(name,arm,run,r):
    m=len(r[name]);u=tuple(r['card']);k=u[0];rs=arm['rows']
    events=[e for t,es in arm['events'] for e in es]
    post=[e for t,es in arm['events'] if t>=m for e in es]
    actions=[play(x) for x in rs]
    assert (u in actions[:m])==(r['use_now'] if name=='current' else not r['use_now'])
    return dict(Y=run['Y'],win=int(run['win']),potions=run['potions'],tail=events.count('hit:LizardTail'),
        fairy=events.count('hit:FairyInABottle'),steps=len(rs),postC=sum(t>=m for t,b in run['settlement']['cs']),
        endpoints=len(run['settlement']['cs']),signals=sum(t>=m-1 and dict(b['powers']).get(target(k),0)>0 for t,b in run['settlement']['cs']),
        later=int(u in actions[m:]),trigger=int('hit:'+k in post) if k in HOOK else None,
        hit=int('hit:'+k in events) if k in HOOK else None,
        active_draw=int(any(e.startswith('draw:') and e.endswith(':0') for t,es in arm['events'] if t<m and actions[t]==u for e in es)),
        auto=sum(e.startswith('play:') and e.endswith(':1') for e in events),B=len(run['B']),C0=run['boundary']['first_C'],
        resume=run['boundary']['next_search'],initial=[x['name'] for x in rs[:m]],cards=[f'{x[0]}+{x[1]}' for x in actions[:m] if x])
def one(ref,stage,lock,blind):
    e=fast(ref);o=fast(e['source']);r=o['r'];job=o['root']['job'];key=r['id'];u=r['card']
    gap=r['delta_hat'];same=next((i for i,(x,y) in enumerate(zip(r['current'],r['alternative'])) if x!=y),None)
    assert same!=None
    estimates=blind.get(key,{})
    if gap!=None and stage!='pilot':assert gap==estimates[W]
    group=r['group'];discovery=lock.get(key) if stage=='confirm' else None
    label=('positive' if discovery>0 else 'negative') if stage=='confirm' else r['reason'] if stage=='extra' else group
    root=dict(panel=stage,id=key,ancestor=anon(r['seed']),group=group,stratum=label,card=u[0],lv=u[1],tags=r['tags'],
        window=r['window'],direction=r['direction'],room=job['room'],enemy=job['enc'],hp=r['hp'],turn=r['turn'],energy=r['energy'],
        step=r['step'],fork_index=same,top=r['top'],deploy=r['deploy'],alt=r['alt'],quote=r['quote'],B_applied=r['applied'],
        delta_hat=gap,band='first' if gap==None else '<=1' if abs(gap)<=1 else '1-5' if abs(gap)<=5 else '>5',
        deployed=r['current'],forced=r['alternative'],discovery=discovery,cpu=o['cpu_ns']/1e9,wall=o['wall'],keys=len(o['keys']),
        all_negative=estimates.get('all_negative'),trace=e['source']['sha256'])
    cases=[]
    for i,(a,b) in enumerate(zip(o['results'],e['batches'],strict=True)):
        assert a['key']==b['key'] and a['counts']['full']==2
        q=dict(panel=stage,id=key,i=i,full=2,nested=a['counts']['nested'])
        for name in ['current','alternative']:
            v=info(name,b['arms'][name],a['runs'][name],r)
            if i==0:
                root[name+'_actions']=v.pop('initial');root[name+'_cards']=v.pop('cards')
            else:
                assert root[name+'_actions']==v.pop('initial') and root[name+'_cards']==v.pop('cards')
            q.update({name[0]+'_'+k:y for k,y in v.items()})
        q.update(diff=q['a_Y']-q['c_Y'],wins=q['a_win']-q['c_win'],pot=q['a_potions']-q['c_potions'])
        cases.append(q)
    seq=[q['diff'] for q in cases]
    root.update(delta=fmean(seq),sd=stdev(seq),rise=sum(q['wins']==1 for q in cases),fall=sum(q['wins']==-1 for q in cases),
        dpot=fmean(q['pot'] for q in cases),dwin=fmean(q['wins'] for q in cases),current_Y=fmean(q['c_Y'] for q in cases),
        alt_Y=fmean(q['a_Y'] for q in cases),current_later=sum(q['c_later'] for q in cases),alt_later=sum(q['a_later'] for q in cases),
        current_draw=sum(q['c_active_draw'] for q in cases),alt_draw=sum(q['a_active_draw'] for q in cases))
    return root,cases
def summarize(k,rs):
    ys=np.array([v['delta'] for v in rs]);n=len(rs)
    assert len(set(v['ancestor'] for v in rs))==n
    rng=np.random.default_rng(26121821)
    lo,hi=np.quantile(ys[rng.integers(n,size=(10000,n))].mean(1),[.025,.975]) if n>1 else (None,None)
    cpu=sum(v['cpu'] for v in rs)
    return dict(zip(('panel','stratum','direction','window','slice','value'),k),roots=n,ancestors=n,
       key_pairs=sum(v['keys'] for v in rs),delta=ys.mean(),lo=lo,hi=hi,positive=int((ys>0).sum()),zero=int((ys==0).sum()),
       negative=int((ys<0).sum()),wins=sum(v['rise'] for v in rs),losses=sum(v['fall'] for v in rs),
       dwin=fmean(v['dwin'] for v in rs),dpot=fmean(v['dpot'] for v in rs),
       gap=fmean(v['delta_hat'] for v in rs) if rs[0]['delta_hat']!=None else None,
       rms_within=sqrt(fmean(v['sd']**2 for v in rs)),mc_se=sqrt(sum(v['sd']**2/v['keys'] for v in rs))/n,
       cpu=cpu,per100=100*n/cpu)
def main():
    safe(True);blind=read(Z/'blind.json');lock=read(Z/'confirm/allocation.json')['discovery']
    index={q['id']:q for q in blind['rows']}
    it=iter(read(Z/'echo.json')['refs']);roots=[];cases=[];groups0=defaultdict(list);counts={}
    for panel in ('pilot','main','extra','confirm'):
        out=[]
        for f in read(Z/panel/'forks.json')['refs']:
            ref=next(it);assert fast(ref)['source']==f
            r,b=one(ref,panel,lock,index);out.extend(b)
            if panel=='pilot':continue
            roots.append(r);cases.extend(b)
            for split,v in [('all','*'),('room',r['room']),('gap',r['band']),('card',r['card'])]:
                groups0[panel,r['stratum'],r['direction'],r['window'],split,v].append(r)
        counts[panel]=dict(full=sum(q['full'] for q in out),nested=sum(q['nested'] for q in out),
             tail=sum(q['a_tail']+q['c_tail'] for q in out),fairy=sum(q['a_fairy']+q['c_fairy'] for q in out),
             resume_missing=sum(q[z+'_resume']==None and q[z+'_steps']>1 for q in out for z in 'ac'))
    assert next(it,None)==None
    table('roots.csv',roots);table('keys.csv',cases);table('contrasts.csv',[summarize(k,rs) for k,rs in sorted(groups0.items())])
    table('blind.csv',blind['rows']);table('features.csv',blind['tests'])
    emit('proof_counts.json',counts);print(counts,flush=True)
if __name__=='__main__':main()
