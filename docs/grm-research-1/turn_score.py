"""Independent native scoring for one-turn predictions, after all choices are saved."""
from tabletop import *
def values(rows,x,t):
    # independent utility, immediate STOP is possible at every recorded node
    result={}
    for row in rows:
        action='' if row[0]==0 else str(row[0])
        assert action not in result and (row[4]==0)==bool(row[19]) and (not action or action[:-1]in result)
        q=x[1]-row[4]
        if not row[19] and row[2]<t:q-=(t-row[2])*2
        z=readings(row)
        result[action]=[q,z]
    return result
def scores(case,ref,pred):
    (index,paths,predicted),p=pred
    assert all(predicted[i]==p[i][paths[i]][0]==max(v[0]for v in p[i].values()) for i in range(4))
    assert index==predicted.index(max(predicted))
    opt=[max(v[0]for v in z.values())for z in ref]
    assert min(opt)>=opt[0]
    diff=max(opt)-opt[0]
    selected=paths[index]
    legal=selected in ref[index]
    executed=selected
    while executed not in ref[index]:executed=executed[:-1]
    cut=not legal and ref[index][executed][1][1]==0
    realized=ref[index][executed][0]
    shared=[(u[k],v[k])for u,v in zip(ref,p)for k in u if k in v]
    n=sum(len(a) for a in ref)
    true_set=set((i,a)for i in range(4)for a in ref[i])
    guessed=set((i,a)for i in range(4)for a in p[i])
    exactset=guessed==true_set
    exact=sum(v==w for v,w in shared)
    cost=max(opt)-realized
    assert cost>=0
    return dict(baseline=opt[0],oracle=max(opt),best_gain=diff,base_pred=predicted[0],gain_pred=max(predicted)-predicted[0],gain_equal=int(max(predicted)-predicted[0]==diff),sign=int((diff>0)==(max(predicted)>predicted[0])),all_values=int(opt==predicted),card=index,plan='s'+selected,executed='s'+executed,legal=int(legal),stopped_by_kill=int(cut),invalid=int(not legal and not cut),card_opt=int(opt[index]==max(opt)),card_gap=max(opt)-opt[index],plan_gap=opt[index]-realized,real=realized,regret=cost,optimal=int(cost==0 and (legal or cut)),states_exact=exact,edges=n,n_pred=len(guessed),common=len(shared),same_tree=int(exactset),tree_ok=int(exactset and exact==n),value_ok=sum(v[0]==w[0]for v,w in shared),delta_error=abs(max(predicted)-predicted[0]-diff))
def process(name):
    base=GAME/name
    lock=js(base/'lock.json')
    assert all(fh(k)==v for k,v in lock['files'].items())
    assert fh(base/'public.gz')==lock['public']
    assert all(fh(base/(k+'.gz'))==v for k,v in lock['arms'].items())
    tasks=unpack(base/'public.gz')
    commands=[u for t in tasks for u in t['commands']]
    traces=dual(name+'-native',commands,'tree')
    refs=[]
    for j,c in enumerate(tasks):
        cases=traces[j*4:j*4+4]
        z=[values(r,c['x'],c['threshold'])for r in cases]
        # all routes not playing the extra card should agree in this projection
        for v in z[1:]:assert {k:r for k,r in v.items()if '4'not in k}==z[0]
        refs.append(z)
    put(base/'proof.gz',refs)
    details=[];totals=[]
    for arm in lock['arms']:
        pred=unpack(base/(arm+'.gz'))
        assert len(pred)==len(tasks)
        rows=[]
        for c,ref,out in zip(tasks,refs,pred):
            rows.append(dict(arm=arm,group=c['group'],rep=c['rep'],**scores(c,ref,out)))
        for group in sorted(set(r['group']for r in rows))+['all']:
            part=[r for r in rows if r['group']==group or group=='all']
            vals={j:sum(r[j] for r in part)for j in part[0]if type(part[0][j])==int and j not in ('rep','card')}
            totals.append(dict(arm=arm,group=group,n=len(part),positives=sum(r['best_gain']>0 for r in part),**vals))
        details+=rows
        print(arm,len(rows),*[vals[k] for k in ('tree_ok','all_values','card_opt','optimal','regret','invalid','edges')])
        safety()
    put(base/'evaluated.gz',details)
    table('turn-'+name,totals)
if __name__=='__main__':
    with job('turn-score-'+sys.argv[1]):process(sys.argv[1])
