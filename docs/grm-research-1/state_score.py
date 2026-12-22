"""Score the predeclared comparison after the forecasts have been hashed."""
from state_policy import *
def guard():
    z=js('response-lock.json')
    assert z['plan']==fh('response-plan.json')
    assert z['public']==fh(V/'public.gz')and z['derived']==fh(V/'derived.json')
    assert all(fh(f)==h for f,h in z['sources'].items())
    assert all(fh(V/'pred'/(k+'.gz'))==h for k,h in z['pred'].items())
    assert all(fh(V/'witness'/(k+'.gz'))==h for k,h in z['answers'].items())
    questions=unpack(V/'public.gz')
    assert len(questions)==z['n']and sample()==questions
    return questions
def respond():
    cases=guard()
    streams=e.dual('response/exam',[cmd for q in cases for cmd in q['commands']],mode='tree')
    forest=[read(s)for s in streams]
    print('trees',len(forest),'nodes',sum(map(len,forest)),put(V/'reference.gz',forest))
def grade(t,u,target):
    r=t['x'][1];p=t['position']
    ref=[plan(target,q,r)for q in t['pressure']]
    plans=[];choices=[];accurate=[];legal=[];dist=0;loss=[]
    for a,b,q in zip(u['choices'],ref,t['pressure']):
        ix,route,scores=a
        true_best=max(b[2])
        accurate.append(scores==b[2])
        choices.append(b[2][ix]==true_best)
        step=route[ix]
        while step not in target[ix]:step=step[:-1]
        end=target[ix][step]
        delta=true_best-(r-end[1]-2*max(0,q-end[3])*int(end[1]>0))
        assert delta>=0
        legal.append(len(step)==len(route[ix])or end[1]==0)
        plans.append(legal[-1]and delta==0)
        dist+=delta;loss.append(delta)
    emitted=sum(map(len,u['paths']))
    wrong=sum(1 for f,b in zip(u['paths'],target)for k,v in f.items()if b.get(k)!=v)
    accepted=any(str(p+1)in k for k in target[1])
    return dict(known=int(accepted),all_paths=int(target==u['paths']),value=int(all(accurate)),hand=int(all(choices)),both=int(all(plans)),low=int(plans[0]),high=int(plans[1]),legal=int(all(legal)),loss=dist,entries=emitted,wrong=wrong,peak=u['peak'])
def analyze():
    cases=guard();ref=unpack(V/'reference.gz')
    all_data=[];groups=[];all_rows={};by_entity=[]
    for arm in NAMES:
        q=unpack(V/'pred'/(arm+'.gz'))
        results=[]
        for i,t in enumerate(cases):
            outcomes=grade(t,q[i],ref[3*i:3*i+3])
            name=t['entity'].rstrip('+')
            flag=bool(js(V/'derived.json')[BASE_ARMS[0]][t['entity']][3])
            results.append(dict(index=i,arm=arm,entity=t['entity'],name=name,topic=t['topic'],available=flag,**outcomes))
        all_data.extend(results)
        def group(v):
            return dict(n=len(v),resolved=sum(r['available']and r['known']for r in v),**{k:sum(r[k]for r in v)for k in outcomes if k!='peak'})
        for name in C:
            v=[r for r in results if r['name']==name]
            by_entity.append(dict(arm=arm,name=name,**group(v)))
        all_rows[arm]=results
        for key in ['all','resolved','absent','0','1','2','3']:
            v=[r for r in results if key=='all' or ((r['available']and r['known']) and key in ('resolved',str(r['topic'])))or (key=='absent'and not (r['available']and r['known']))]
            g=dict(arm=arm,split=key,**group(v));groups.append(g)
            if key=='resolved':print(arm,*[g[k]for k in ['n','all_paths','value','hand','both','loss','legal']])
    print(put(V/'audit.gz',all_data))
    table('response-arms',groups);table('response-card',by_entity)
    pairs=[];loo=[]
    for other in NAMES:
        if other=='Dominate':continue
        for k in ['all_paths','hand','both','value','loss']:
            v=defaultdict(list)
            for a,b in zip(all_rows['Dominate'],all_rows[other]):
                if a['available']and a['known']:v[a['name']].append(a[k]-b[k])
            group=np.array([np.mean(u)for u in v.values()]);m=len(group)
            diff=np.array([r for u in v.values()for r in u])
            rng=np.random.default_rng(950115)
            sample0=group[rng.integers(m,size=(5000,m))].mean(1)
            lo=[]
            for i,name in enumerate(v):
                dropped=np.delete(group,i).mean()
                lo.append(dropped)
                loo.append(dict(other=other,key=k,except_for=name,effect=dropped))
            row=dict(other=other,key=k,n=len(diff),entities=m,delta=diff.mean(),macro=group.mean(),gain=(diff>0).sum(),loss=(diff<0).sum(),min_drop=min(lo),max_drop=max(lo),lo=np.percentile(sample0,2.5),hi=np.percentile(sample0,97.5))
            if other=='StrikeIronclad':print(row)
            pairs.append(row)
    table('response-paired',pairs);table('response-exclude',loo)
if __name__=='__main__':
    for c in sys.argv[1:]:
        with job('response-'+c):dict(truth=respond,analyze=analyze)[c]()
