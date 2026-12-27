"""Evaluation using policies with a shared continuation at the actual choice."""
from stats3 import *
from pilot3 import delta
def tab(name):
    with (DOC/(name+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def word(row):return list(row[1].to_bytes(row[2],'little'))
def spell(row):return ' '.join(map(str,word(row)))
def pot(row):return int(any(x in DRINK for x in word(row)))
def early(row):return int(row[4]>0 and not row[5])
def pilot():
    sample=get('pilot/plan.gz')['rows']
    cases=get('pilot/prices.gz')
    field=[]
    for c in cases:
        g,a,b=c['ix']
        x=c['menu']
        q=dict(rank=c['rank'],pos=c['pos'],turn=int(c['crossed']),width=len(x),active=max(map(early,x)),drink=max(map(pot,x)),
          g=g,old=a,new=b,change=int(a!=b),old_path=spell(x[a]),new_path=spell(x[b]),fallback=sum(c['cuts'][0][:2]))
        for i,n in enumerate(['mu','G1']):
            for k,p,t in [('switch',a,b),('old',g,a),('new',g,b)]:
                vals=delta(c['quotes'][i],p,t)
                assert vals is not None
                q[n+'_'+k]=mean(vals)
                if k=='switch':q[n+'_d1'],q[n+'_d2']=vals
        field.append(q)
    table('PILOT.csv',field)
    active=[q for q in field if q['change']]
    stats=dict(choices=len(field),changes=len(active),active=sum(r['active'] for r in field),drink=sum(r['drink'] for r in field),
       prior=sum(not r['turn'] for r in field),multi=sum(sum(r['state'][k+3]>0 for k in (0,1,2,57,233))>1 for r in sample),
       n=len(sample),new_vs_old=mean(q['G1_switch'] for q in field),new_vs_G1=mean(q['G1_new'] for q in field),
       old_vs_G1=mean(q['G1_old'] for q in field),on_change=mean(q['G1_switch'] for q in active),
       mu_change=mean(q['mu_switch'] for q in active),consistent=sum(q['G1_d1']*q['G1_d2']>0 for q in active),
       flips=sum(q['mu_switch']*q['G1_switch']<0 for q in active),stable_flips=sum(q['mu_d1']*q['mu_d2']>0 and
            q['G1_d1']*q['G1_d2']>0 and q['mu_switch']*q['G1_switch']<0 for q in active),
       worst=min(active,key=lambda q:q['G1_switch']),best=max(active,key=lambda q:q['G1_switch']))
    table('PILOT_RUNS.csv',[dict(rank=r['rank'],condition=i,arm=a,paid=v['paid'],potions=drinks(v),wall=v['wall']/1e6,cpu=v['cpu']/1e6)
              for r in sample for i,data in enumerate(get('pilot/'+r['rank']+'.gz')) for a,v in data.items()])
    save(DOC/'PILOT.json',stats)
    print('pilot',stats)
def band(p):
    return '0-.5' if p<.5 else '.5-1' if p<1 else '1-2' if p<2 else '2-5' if p<5 else '5+'
def groups():
    cfg=valid()
    out=[];summary=[];balances=[]
    for gen in [2,3]:
        p,c=('G1','G2a') if gen==2 else ('G2a','G3a')
        for room in ['Normal','Weak']:
            choices=Counter()
            roots=[r for r in sel('L',cfg) if r['room']==room]
            events=[]
            for r in roots:
                z=get(f"gaps{gen}/"+r['rank']+'.gz')
                choices.update(z['choices'])
                local=[]
                for e in z['events']:
                    q=z['prices'][e['key']]
                    older=q['menu'][q['p']];new=q['menu'][q['q']]
                    est=q['estimate']
                    scores=q['delta']
                    size=len(q['menu'])
                    rec=dict(gen=gen,room=room,rank=r['rank'],enemy=r['enemy'],condition=e['condition'],pos=e['pos'],
                      stage=e['tag'],turns=e['turns'],key=e['key'][:16],width=size,wide='12' if size==12 else '2-11',
                      p=q['p'],q=q['q'],parent=spell(older),child=spell(new),before=pot(older),after=pot(new),
                      draw0=early(older),draw1=early(new),cost0=older[3],cost1=new[3],pred=est,band=band(est),
                      d1=scores[0] if scores else None,d2=scores[1] if scores else None,actual=mean(scores) if scores else None)
                    events.append(rec);local.append(rec)
                runs=load('L',r)
                net=mean(v[p]['paid']-v[c]['paid'] for v in runs)
                balances.append(dict(gen=gen,room=room,rank=r['rank'],net=net,choices=sum(z['choices'].values()),visits=len(local),
                    price=sum(q['actual'] for q in local if q['actual'] is not None)/cfg['tails'],
                    predicted=sum(q['pred'] for q in local)/cfg['tails'],cuts=sum(q['actual'] is None for q in local)))
            out.extend(events)
            splits=defaultdict(list)
            for v in events:
                for col in ['all','stage','band','wide','stage-width','potion','draw']:
                    tag={'all':'all','stage-width':v['stage']+'/'+v['wide'],'potion':str(v['after']-v['before']),
                        'draw':str(v['draw1']-v['draw0'])}.get(col,v.get(col))
                    splits[col,tag].append(v)
            for (kind,tag),items in splits.items():
                z=[v for v in items if v['actual'] is not None]
                total=sum(choices.values()) if kind=='all' else choices[tag] if kind=='stage' else ''
                if not z:continue
                row=dict(gen=gen,room=room,kind=kind,segment=tag,visits=len(items),unique=len({v['key'] for v in items}),choices=total,
                  cuts=len(items)-len(z),pred=mean(v['pred'] for v in z),actual=mean(v['actual'] for v in z),
                  per_run=sum(v['actual'] for v in z)/(len(roots)*cfg['tails']),same_sign=sum(v['d1']*v['d2']>0 for v in z),
                  both_zero=sum(v['d1']==v['d2']==0 for v in z),better=sum(v['actual']>1e-10 for v in z),
                  worse=sum(v['actual']< -1e-10 for v in z),harm1=sum(v['actual']< -1-1e-10 for v in z),
                  harm5=sum(v['actual']< -5-1e-10 for v in z))
                summary.append(row)
                if kind=='all':print(row)
    table('EVENTS.csv',out);table('AUDIT.csv',summary);table('BALANCE.csv',balances)
    result=[]
    for g in [2,3]:
        for room in ['Normal','Weak']:
            rows=[v for v in balances if v['room']==room and v['gen']==g]
            for col in ['net','price','predicted','error']:
                a=[v[col] if col!='error' else v['net']-v['price'] for v in rows]
                result.append(dict(gen=g,room=room,measure=col,n=len(rows),hp=mean(a),lo=ci(a)[0],hi=ci(a)[1]))
    table('RECONCILE.csv',result)
def native_context():
    # Descriptive discrete convolution. 1 of 16 paired math conditions per
    # entry. The native and mathematical random mechanisms need not be iid.
    cfg=valid()
    native={(v['rank'],v['arm']):v for v in tab('NATIVE') if v['wave']=='results'}
    rows=[];res=[]
    for room in ['Normal','Weak']:
        panel=[r for r in sel('physical',cfg) if r['room']==room]
        for a,b in [('mu','G1'),('G1','G2a'),('G2a','G3a'),('G1','G3a'),('mu','G3a')]:
            hist={0:1.};total=0;ds=[];deaths=0
            for r in panel:
                t=r['rank']
                q,z=native[t,a],native[t,b]
                deaths+=int(q['death'])+int(z['death'])
                obs=int(q['paid'])-int(z['paid'])
                total+=obs
                diff=[v[a]['paid']-v[b]['paid'] for v in load('L',r)]
                ds.append(mean(diff))
                rows.append(dict(room=room,rank=t,base=a,test=b,native=obs,math=mean(diff),gap=obs-mean(diff)))
                m=defaultdict(float)
                for k,v in hist.items():
                    for j,c in Counter(diff).items():m[k+j]+=v*c/len(diff)
                hist=m
            assert abs(sum(hist.values())-1)<1e-8
            c=0.;lo=None
            for k in sorted(hist):
                c+=hist[k]
                if c>=.025 and lo is None:lo=k
                if c>=.975:hi=k;break
            n=len(panel)
            res.append(dict(room=room,base=a,test=b,n=n,deaths=deaths,native=total/n,math=mean(ds),lo=ci(ds)[0],hi=ci(ds)[1],
               one_low=lo/n,one_high=hi/n,at_most_native=sum(v for k,v in hist.items() if k<=total),
               at_least_native=sum(v for k,v in hist.items() if k>=total)))
    table('CONTEXT.csv',rows);table('CONTEXT_AVG.csv',res)
if __name__=='__main__':
    for op in sys.argv[1:]:{'pilot':pilot,'gaps':groups,'context':native_context}[op]()
