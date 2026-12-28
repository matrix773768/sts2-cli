"""Post-lock analysis. Payoff always positive for savings; one cluster per original world."""
from match6 import *
import random,math
def effect(name,what,arr):
    vals=list(arr.values());n=len(vals);assert n>1
    rng=random.Random(62025)
    xs=sorted(sum(rng.choices(vals,k=n))/n for _ in range(10000))if any(vals)else [0]*10000
    low=min(arr,key=arr.get);high=max(arr,key=arr.get);k=max(arr,key=lambda j:abs(arr[j]))
    return dict(arm=name,metric=what,N=n,mean=mean(vals),low=xs[249],high=xs[9749],plus=sum(v>0 for v in vals),
        flat=vals.count(0),minus=sum(v<0 for v in vals),worst=arr[low],world=low,best=arr[high],top=high,omitted=k,
        drop=mean(v for j,v in arr.items()if j!=k))
def times(x,field):
    a=sorted(v[field]/1e6 for v in x)
    return dict(zip([field+k for k in ('_ms','_median','_p95','_max','_total')],[mean(a),median(a),a[math.ceil(.95*len(a))-1],a[-1],sum(a)]))
def gather():
    z=lock();samples=[get(f'math/{k}.gz')for k in range(512)]
    known={x['master']for x in group('test')}
    timelines=[];flows=[];pairs=[];detail=[];status=[];stages=[];t=[]
    for name in labels(0,0):
        vs=[q['games'][name]for q in samples if name in q['games']]
        arm,var=name.split('-')
        ref=[q['games'][arm+'-B']for q in samples if name in q['games']]
        jlist=[j for v in vs for j in v.get('J',[])]
        timelines.append(dict(arm=name,n=len(vs),paid=mean(v['B'][0][0]for v in vs),drink=sum(v['B'][0][3]for v in vs),
            changed=sum(flat(v)!=flat(b)for v,b in zip(vs,ref)),requests=len(jlist),take=sum(prior.control(v)!=None for v in vs),
            ratio=sum(v['wall']for v in vs)/sum(v['wall']for v in ref),request_ms=sum(j[-1]for j in jlist)/1e6/len(vs),
            **times(vs,'wall'),**times(vs,'cpu'),**times(vs,'ns')))
        if var in ('B','C','X'):continue
        cj=Counter();rj=Counter();ds=[];work=[]
        for v in vs:
            for j in v.get('J',[]):
                t0=v['T'][j[0]];a=[u for u in v['A6']if u[0]==j[0]]
                q=a[0];others=a[1:]
                changed=j[4]!=0
                cj.update(requests=1,n=len(a),strict=int(j[4]==1),heuristic=int(j[4]==3),on_first=int(j[4]==1 and j[1]==1),
                    admitted_on_turn1=int(t0[8]==1),multilaw=sum(u[10]>1 for u in a),support_failed=sum(not u[9]for u in a),
                    old_raised=int(q[7]>q[4]*Q),old_known=int(q[8]!=INF),old_exact=int(q[8]==q[7]),
                    alternatives_upper=int(any(u[8]<INF for u in others)),proved_worse=sum(u[7]>q[8]for u in others),
                    keep_all=int(bool(others)and all(u[7]>=q[8]for u in others)),exact_all=int(all(u[7]==u[8]for u in a)),
                    strict_old_open=int(j[4]==1 and q[8]==INF),menu_certified=j[10],tree_changed=int(j[24]>0),root_moved=int(j[26]!=0),
                    old_out=int(q[5]*Q<q[7]*10**9-2*Q or (q[8]<INF and q[5]*Q>q[8]*10**9+2*Q)),
                    challenger_raised=sum(u[7]>u[4]*Q for u in others),no_switch=int(not changed),
                    missed_by_bound=int(bool(others)and any(u[8]==INF for u in others)and q[8]>min(u[7]for u in others)))
                rj.update(dict(zip('nodes edges rows hits turn step work support binding tree_states tree_solved tree_edges corrections deeper'.split(),j[12:26])))
                work.append(j[12])
                if j[4]!=1:rj['nonproof_nodes']+=j[12]
                ds.extend(d for d in v.get('D',[])if d[0]==j[0])
        flows.append(dict(arm=name,games=len(vs),asking=sum(bool(v.get('J'))for v in vs),**cj))
        t.append(dict(arm=name,**rj,node_p50=median(work),node_p95=sorted(work)[math.ceil(.95*len(work))-1],node_max=max(work),
            common_pairs=len(ds),overlap=sum(d[2]>0 for d in ds),partial=sum(0<d[2]<d[3]for d in ds),
            equal=sum(d[2]==d[3]for d in ds),diff_strict=sum(d[5]and d[4]<0 for d in ds)))
        if var=='T':continue
        for level in range(3):
            for cond in ('old','other'):
                u=[]
                for v in vs:
                    for j in v.get('J',[]):
                        a={b[1]:b for b in v['A6']if b[0]==j[0]}
                        u.extend((m,a[m[2]])for m in v.get('M',[]) if m[0]==j[0]and m[1]==level and (m[2]==j[2])==(cond=='old'))
                if u:
                    stages.append(dict(arm=name,subject=cond,level=level,n=len(u),extra=sum(m[3]>a[4]*Q for m,a in u),
                        finite=sum(m[4]<INF for m,a in u),exact=sum(m[4]==m[3]for m,a in u),median_nodes=median(m[8]for m,a in u),
                        median_ms=median(m[12]for m,a in u)/1e6))
    for q in samples:
        g=q['games'];p=q['pos']
        for name in labels(q['i'],q['k']):
            arm,var=name.split('-')
            if var=='B':continue
            x=g[name];b=g[arm+'-B'];a=b['B'][0];d=x['B'][0]
            step=next((u[0]for u in x['T']if u[4]),None)
            item=dict(pos=p,arm=name,world=q['world'],overlap=int(q['world']in known),base=a[0],cost=d[0],saving=a[0]-d[0],
                before=a[3],after=d[3],different=int(flat(b)!=flat(x)),requests=len(x.get('J',[])),step=-1 if step==None else step,
                method='tree'if step==None else 'legacy'if var=='X'else 'proof'if x['T'][step][4]==1 else 'estimate',
                wall_ms=x['wall']/1e6,base_ms=b['wall']/1e6)
            detail.append(item)
            if step!=None and var!='X':status.append(item)
    plans={k:[k]for k in ('E-P','J51-P','J173-P','E-H','E-C','E-X','E-T')}
    plans.update(S=['J51-P','J173-P'],matched=['E-P'])
    for key,variants in plans.items():
        for subset in (('all','fresh','repeat')if key in ('E-P','S','E-H','E-T')else ('all',)):
            hp=defaultdict(list);pots=defaultdict(list)
            for u in detail:
                if u['arm']not in variants or (subset!='all'and bool(u['overlap'])!=(subset=='repeat')):continue
                o=samples[u['pos']]['games']['E-C']['B'][0]if key=='matched'else [u['base'],0,0,u['before']]
                hp[u['world']].append(o[0]-u['cost']);pots[u['world']].append(o[3]-u['after'])
            for metric,a in [('hp',hp),('potion',pots)]:
                assert all(len(b)==len(variants)*(1 if key in ('E-T','E-X')else 4)for b in a.values())
                pairs.append(dict(group=subset,**effect(key,metric,{j:mean(v)for j,v in a.items()})))
    for name,items in [('TIMING',timelines),('PAIR',pairs),('FLOW',flows),('WORK',t),('STAGES',stages),('SWITCH',status),('LEDGER',detail)]:
        table(name+'.csv',items);print(name,len(items))
    print([(q['arm'],q['mean'],q['low'],q['high'])for q in pairs if q['group']=='all' and q['metric']=='hp'])
def native():
    z=lock();rows=[];cost=[];effects=[]
    for arm in ('P','B','R'):
        vs=[]
        for j in range(32):
            games=get(f'native/{j}.gz')['games'];v=games[arm];b=games['B'];p=games['P']
            vs.append(v['clock'])
            ds=v.get('decisions',[])
            rows.append(dict(i=j,arm=arm,loss=v['loss'],won=int(not v['death']),drink=v['drink'],settled=v['settled'],actions=len(v['tape']),
                requests=sum(len(d['ctrl'].get('J',[]))for d in ds),changed=int(v['tape']!=b['tape']),
                take=int(any(d['ctrl']['T'][0][4]==1 for d in ds)),wall_ms=v['clock']['wall']/1e6,cpu_ms=v['clock']['cpu']/1e6,
                ratio=v['clock']['wall']/p['clock']['wall'],saved=b['loss']-v['loss']))
        u=rows[-32:];high=max(u,key=lambda k:k['ratio'])
        cost.append(dict(arm=arm,n=len(vs),paid=mean(x['loss']for x in u),settled=mean(x['settled']for x in u),won=sum(x['won']for x in u),
            changed=sum(x['changed']for x in u),potions=sum(x['drink']for x in u),requests=sum(x['requests']for x in u),proofs=sum(x['take']for x in u),
            max_ratio=high['ratio'],slowest=high['i'],above20=sum(x['ratio']>20 for x in u),**times(vs,'wall'),**times(vs,'cpu')))
        if arm!='B':effects.append(effect(arm,'hp', {z['native'][x['i']][3]:x['saved']for x in u}))
    table('REAL.csv',rows);table('NATIVE.csv',cost);table('PHYSICAL.csv',effects);print(cost)
if __name__=='__main__':
    for method in sys.argv[1:]:globals()[method]()
