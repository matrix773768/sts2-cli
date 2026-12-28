"""Counterfactual checks use two unused blocks. No updating from either block."""
from diff4 import *
from data4 import comparable
def direction(x):return (x>1e-6)-(x< -1e-6)
def score(label):
    fit=label=='branches'
    data=group('fit'if fit else 'diag')
    plan=get(label+'/plan.json')['plan']
    models=models4('J')
    gaps=[];loss=[];events=[];visits=[]
    with serve('v1',models)as p,serve('v35p')as old:
        for i,where in enumerate(plan):
            f=get(f'{label}/{i}.gz')
            r=data[where['row']]
            assert r['entry']==f['entry']
            if fit:
                h=head(p,r,0,58,list(range(5,5+len(models))),state=f['s'])
                assert [a[:23]for a in h['a']]==f['a']
                for tag,u in f['arms'].items():visits.append(dict(root=i,tag=tag,alternative=u,take=h['idx'],enc=r['enc']))
            else:
                sheet=get(f'diag01/sheet{i}.gz')
                assert sheet['models']==models
                z=sheet['z'];h=z['h']
            runs=f['runs'];n=len(runs)//2
            lut={key(a):a[0]for a in f['a']}
            totals=[{j:mean(d[str(j)]['B'][0][0]for _,d in sub)for j in f['items']}for sub in [runs[:n],runs[n:]]]
            pilot,held=totals
            ref=min(pilot,key=pilot.get);root=h['idx']
            assert ref in held
            tags={}
            for j in f['items']:
                a=f['a'][j];actions=list(a[19].to_bytes(a[20],'little'))
                probe=ask(old,r,'play',[*f['s'],1,2,*[v for u in actions for v in (u,1)]])
                assert sum(s[0]for s in probe['C'])==runs[0][1][str(j)]['X'][0][2]
                state=f['s']
                flags=['all','turn'if a[7]else 'draw'if a[6]else 'other']
                if any(t in [82,84,85,86,87,92,94,95,96,97]for t in actions):flags.append('potion')
                if any(c[0]and u!=0 for u,c in zip(actions,probe['C'])):flags.append('non_end_paid')
                if any(st[3+k]for st in probe['S']for k in (34,50,145,295,302,303)):flags.append('delayed_counter')
                hp=[3,4,5,60,236]
                if sum(state[m]>0 for m in hp)>1:
                    flags.append('multi')
                    if probe['B'][0][0] or any(any(state[m]>0 and not st[m]for m in hp)for st in probe['S']):flags.append('multi_kill')
                if j<h['n']:
                    flags+=['large'if abs(a[9]-a[8])>=3e9 else 'small']
                    if not a[10]:flags+=['unopened']
                tags[j]=flags
                events.append(dict(group=label,row=i,j=j,first=pilot[j],second=held[j],flags='|'.join(flags)))
            def evaluate(model,seed,stage,menu,ix):
                candidates={lut[key(a)]:a[ix]/1e9 for a in menu}
                if not fit:
                    pick=min(candidates,key=candidates.get)
                    top=sorted(candidates,key=candidates.get)[:4]
                    wrong=held[pick]-held[ref]
                    loss.append(dict(model=model,seed=seed,stage=stage,row=i,action=pick,ref=ref,actual=held[pick],delta=wrong,
                        over5=int(wrong>5),top4=int(ref in top),match=int(ref==pick),changed=int(pick!=root),flip=int(pick!=h['idx'])))
                if root not in candidates:return
                for j,val in candidates.items():
                    if j==root or j not in held:continue
                    delta=held[j]-held[root];est=val-candidates[root];old=pilot[j]-pilot[root]
                    flags=list(tags[j])
                    if fit:flags+=['max_shift'if k=='large'else k for k,n0 in f['arms'].items()if n0==j]
                    gaps.append(dict(model=model,seed=seed,stage=stage,row=i,j=j,flags=flags,est=est,blockA=old,blockB=delta,
                        error=abs(est-delta),wrong=int(direction(delta)*direction(est)<0),both=int(direction(delta)*direction(est)!=0),
                        tie=int(direction(est)==0 and direction(delta)!=0)))
            a=[q for q in h['a'][:h['n']]if not fit or q[0]in f['items']]
            evaluate('G',0,'prior',a,8);evaluate('G',0,'fixed',a,9)
            for k,m in enumerate(models):
                arm,seed=('M',m)if isinstance(m,int)else (m[1],int(m[2:]))
                evaluate(arm,seed,'prior',a,23+2*k);evaluate(arm,seed,'fixed',a,24+2*k)
                if not fit:
                    evaluate(arm,seed,'own',z['normal'][k]['q']['a'],9)
                    evaluate(arm,seed,'initial',z['normal'][k]['d']['a'],8)
    save(f'score/{label}-raw2.gz',dict(gaps=gaps,loss=loss,events=events,visits=visits))
    sets=defaultdict(list)
    for v in gaps:
        for k in v['flags']:sets[v['model'],v['stage'],k].append(v)
    rows=[]
    for (m,s,k),seq in sets.items():
        if k!='all'and m not in ('G','J','T','K','Q'):continue
        if k not in ('all','small','large')and m not in ('G','J'):continue
        rows.append(dict(group=label,model=m,stage=s,tag=k,n=len(seq),**{a:mean(v[a]for v in seq)for a in ['est','blockA','blockB','error']},
            wrong=sum(v['wrong']for v in seq),both=sum(v['both']for v in seq),tie=sum(v['tie']for v in seq)))
    if loss:
        out=[]
        for model in ['G','M','F','R','Q','T','J','K']:
            for stage in ['prior','fixed','own','initial']:
                a=[q for q in loss if q['model']==model and q['stage']==stage]
                if a:out.append(dict(model=model,stage=stage,n=len(a),**{k:mean(t[k]for t in a)for k in ['actual','delta']},
                    **{k:sum(t[k]for t in a)for k in ['over5','top4','match','changed']}))
        table('DEV-RANK.csv',out)
        for z in out:
            if z['model']in ['G','J']:print(z)
    table(label.upper()+'-GAPS.csv',rows)
    print(label,len(events),Counter(t for z in events for t in z['flags'].split('|')))
if __name__=='__main__':
    for group_name in sys.argv[1:]:score(group_name)
