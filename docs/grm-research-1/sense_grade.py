"""Call the simulator only after collecting all policies. No feedback into predictions."""
from sense_apply import *
def lockcheck():
    cfg=receipt()
    proof=js('multiple-lock.json')
    assert proof['plan']==fh('multiple-plan.json')and proof['new']==fh(V/'new.gz')and proof['adapt']==fh(V/'adapt.json')
    for who,r in proof['predictions'].items():
        assert r['digest']==fh(V/'pred'/(who+'.gz'))and r['weights']==fh(V/'pred'/(who+'.json'))
    assert cfg['arms']==list(proof['predictions'])
    return proof
def bench():
    lockcheck()
    cases=unpack(V/'public.gz')
    q=[command for row in cases for command in row['commands']]
    y=bridge.dual('multiple/test',q,'tree')
    traces=[{str(v[0]).lstrip('0'):projection(v)for v in traj}for traj in y]
    assert len(traces)==3456
    print(put(V/'native.gz',traces),len(traces),sum(map(len,traces)))
def evaluate(x,pressure,paths,true,moves):
    acc=[True]*4;loss=illegal=0
    acc[0]=paths==true
    for p,(k,seq,v)in zip(pressure,moves,strict=True):
        assert [k,seq,v]==choose(paths,p,x[1])
        best=choose(true,p,x[1])[2]
        acc[1]&=v==best
        acc[2]&=best[k]==max(best)
        if seq[k]not in true[k]:
            acc[3]=False;illegal+=1;continue
        t=true[k][seq[k]]
        actual=x[1]-t[1]-int(t[1]>0)*2*max(0,p-t[3])
        assert actual<=max(best)
        loss+=max(best)-actual
        acc[3]&=actual==max(best)
    return [*map(int,acc),illegal,loss]
MEAS=['tree','values','pick','execute','invalid','loss_valid']
def grade():
    proof=lockcheck()
    cases=unpack(V/'public.gz')
    good=unpack(V/'native.gz');info=[];by={};score=[];details=[]
    for arm,receipt0 in proof['predictions'].items():
        rows=unpack(V/'pred'/(arm+'.gz'))
        assert len(rows)==receipt0['n']
        tally=defaultdict(list)
        for i,paths,signals,moves in rows:
            task=cases[i];panel=task['panel']
            answers=good[3*i:3*i+3]
            outcomes=evaluate(task['x'],task['pressure'],paths,answers,moves)
            details.append(dict(id=i,arm=arm,panel=panel,field=task['field'],form=task['form'],**dict(zip(MEAS,outcomes))))
            tally[panel].append(outcomes)
            tally[(panel,task['field'])].append(outcomes)
        for key,items in tally.items():
            if isinstance(key,tuple):panel,field=key
            else:
                panel=key;field='all'
                by[arm,panel]=np.array(items)
            row=dict(arm=arm,panel=panel,field=field,n=len(items),**dict(zip(MEAS,np.sum(items,0))))
            score.append(row)
            if field=='all':print(row,flush=True)
    rng=np.random.default_rng(9175248);paired=[];removed=[]
    for (who,panel),a in by.items():
        if who=='independent':continue
        rules=[c for c in cases if c['panel']==panel]
        assert len(a)==len(rules)==576
        base=by['independent',panel]
        cols=np.array([r['field']for r in rules]);names=np.array([r['form'].strip('+')for r in rules])
        indices=np.hstack([rng.choice(np.flatnonzero(cols==k),size=(5000,144))for k in GROUPS])
        for j in range(4):
            d=base[:,j]-a[:,j];low,high=np.quantile(d[indices].mean(1),[.025,.975])
            gains=[]
            for name in sorted(set(names)):
                contrast=d[names!=name].mean()
                gains.append(contrast)
                removed.append(dict(panel=panel,second=who,metric=MEAS[j],omit=name,change=contrast))
            paired.append(dict(panel=panel,second=who,metric=MEAS[j],n=len(d),gain=(d>0).sum(),loss=(d<0).sum(),delta=d.mean(),lo=low,hi=high,min_omit=min(gains),max_omit=max(gains)))
    dest=dict(details=table('multiple-by-root',details),report=table('multiple-results',score),pairs=table('multiple-paired',paired),omit=table('multiple-omit',removed))
    print(put('multiple-account.json',dict(identity=fh('multiple-lock.json'),native=fh(V/'native.gz'),trees=len(good),states=sum(map(len,good)),tables=dest)))
if __name__=='__main__':
    mode=sys.argv[1]
    with job('multi-'+mode):{'native':bench,'grade':grade}[mode]()
