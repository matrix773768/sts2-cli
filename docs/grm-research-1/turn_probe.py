"""Active discrimination of ties. Local public endpoints only. No test roots used."""
from turn_model import *
import tabletop as env
from collections import Counter
def hypotheses():
    one=js(GAME/'learned4.json')
    out=[]
    for a in one['hypotheses']:
        if a['n']:continue
        for v in product(*a['ties']):
            for cascade in ('chain','single'):
                model={'order':a['order'],'buff':a['buff'],'effects':[KERNELS[i]for i in v]}
                out.append(dict(name=','.join(map(str,v))+'/'+cascade,model=model,mode=cascade))
    return out
def probe_list():
    deck=js(GAME/'deck.json')
    counts=[(0,0,3,5,0),(0,2,0,6,0),(3,0,0,4,3),(0,2,4,0,3),(0,3,4,5,0),(0,1,3,4,3)]
    out=[]
    for h in (80,6):
        for j,state in enumerate(counts):
            for a in env.TRAIN:
                out.append([a,deck[a],[4,h,0,0,*state]])
    return out
def active(beliefs,pool,table0,rng=None):
    ids=list(range(len(beliefs)));T=np.array(table0);taken=[];curves=[]
    while len(ids)>1:
        gain=[]
        for j in range(len(pool)):
            v=Counter(tuple(u)for u in T[ids,j]);score=len(ids)**2-sum(a*a for a in v.values())
            gain.append((score,-sum(x>0 for x in pool[j][2][4:]),-j))
        best=max(gain)
        if best[0]<=0 or len(taken)>=20:break
        j=-best[-1] if rng is None else int(rng.choice([i for i in range(len(pool))if i not in taken]))
        # The physical oracle is called only for the selected index. The 20-step
        # shuffled comparators below instead reuse the cached development panel.
        taken.append(j)
        obs=yield j
        ids=[i for i in ids if list(table0[i][j])==obs]
        assert ids
        curves.append((len(taken),j,best[0],ids))
    yield {'uses':taken,'curves':curves,'kept':ids}
def run_active():
    h=hypotheses();p=probe_list();hist=unpack(GAME/'examples.gz')
    for a in h:
        for _,card,x,_,_,y in hist:assert advance(x,card,a['model'],a['mode'])[:8]==tuple(y)
    pred=[[list(advance(x,a,m['model'],m['mode'])[:8])for _,a,x in p]for m in h]
    put(GAME/'probe'/'pool.gz',dict(pool=p,models=h,pred=pred))
    trial=active(h,p,pred)
    q=next(trial)
    while type(q)==int:
        label,card,x0=p[q]
        command=env.cmd(190470000+q,[card],x0)
        put(GAME/'probe'/f'choose-{q}.json',dict(q=q,command=command,forecasts=[a[q]for a in pred]))
        raw0=env.dual('probe/use'+str(q),[command])
        z=env.readings(raw0[0][1]);print(label,q,z)
        q=trial.send(z)
    chosen=h[q['kept'][0]]
    print('posterior',q['kept'],[h[i]['name']for i in q['kept']])
    # Canonical cost tie after observed answers, direct increments first.
    put(GAME/'probe'/'fitted.json',dict(model=chosen,trace=q))
    # Optional comparator. Fitting above complete and cannot see other answers.
    all_cmds=[env.cmd(190470000+i,[a],x)for i,(_,a,x)in enumerate(p)]
    gold=env.dual('probe/full',all_cmds)
    obs=[env.readings(z[1])for z in gold]
    kept=[i for i,r in enumerate(pred)if r==obs]
    assert q['kept']==kept
    data=[]
    for seed in [0,772811,772819,772837,772849,772853,772861,772883]:
        gen=active(h,p,pred,np.random.default_rng(seed) if seed else None)
        u=next(gen)
        while type(u)==int:u=gen.send(obs[u])
        data.append(dict(mode='active'if not seed else'shuffle',seed=seed,calls=len(u['uses']),kept=str(u['kept']),observations=str(u['uses']),sizes=str([len(a[-1])for a in u['curves']])))
    table('turn-probe',data)
def calibration():
    carddb=js(GAME/'deck.json')
    cat=env.call(0,'catalog',[])
    classes={str(a[0]):cat[a[0]//2]['forms'][a[0]%2]['kind'] for a in carddb.values()}
    tests=[]
    contrasts=['StrikeIronclad','DefendIronclad','Inflame']
    for name in env.OTHER:
        for up in (0,1):
            k=name+'+'*up
            for aux in [None]+contrasts:
                tests.append((k,aux))
    state=[6,80,0,0,0,0,0,0,0]
    commands=[env.cmd(190471000+i,[carddb[k]]+([carddb[l]] if l else []),state)for i,(k,l)in enumerate(tests)]
    forests=env.dual('probe/calibration',commands,'tree')
    params={};records=[]
    for (k,l),tree in zip(tests,forests):
        z={r[0]:env.readings(r)for r in tree}
        assert 1 in z
        code,_,hit,_,_,initial=carddb[k];key=str(code)
        if l is None:
            dmg=state[1]-z[1][1]
            match=[m for m in range(6)if m*hit==dmg]
            assert match,(k,dmg)
            params[key]=dict(count=match[0],special=[])
            records.append(dict(first=k,following='',printed=hit,old=initial,observed=dmg,learned=match[0],discount=''))
        else:
            assert 12 in z
            a=carddb[l]
            discount=a[1]-z[1][0]+z[12][0]
            if discount>0:params[key]['special'].append(classes[str(a[0])])
            records.append(dict(first=k,following=l,printed=hit,old=initial,observed=z[1][0]-z[12][0],learned=params[key]['count'],discount=discount))
    table('turn-calibrate',records)
    print('recovered',[(k,v)for k,v in params.items() if v['special']])
    put(GAME/'probe'/'card-local.json',dict(parameters=params,kinds=classes))
if __name__=='__main__':
    with job('turn-active'):run_active()
    with job('turn-local'):calibration()
