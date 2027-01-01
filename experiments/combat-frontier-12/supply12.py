"""Separate precommitted paired value differences and ex post demand decompositions."""
from measures12 import *
from law12 import states,pressure,valid
def split(c,now=0):
    aa,ab,ba,bb=c
    p=[ba-bb,aa-ba];q=[aa-ab,ab-bb]
    assert sum(p)==sum(q)==aa-bb
    return p,q,now+aa-bb
def curve(nodes):
    r=nodes[0]['b'];e=r['enemies'][0]
    if not valid(e):return []
    out=[]
    for i,b,path,plays,cost,legal in states(nodes):
        if not b or not b['enemies'] or e['kind']!=b['enemies'][0]['kind']:continue
        h=b['enemies'][0]['hp']
        if h>=1000000:continue
        out.append([max(0,e['hp']-max(0,h)),b['block'],cost,path])
    return out
def rectangles():
    # Observed next-hand supplies. Evaluate each actual executable menu against both
    # workloads. Guard against foresight: this decomposition never feeds a policy.
    assert split([6,10,3,9],5)[2]==2
    out=[];n=Counter()
    for p in sorted((W/'pairs/dev').glob('*.gz')):
        v=read(p);r=v['r'];known=set()
        for w in range(1,9):
            pair=v['z'][2*w:2*w+2]
            if not all(t['nodes'] for t in pair):continue
            a,b=[t['nodes'][0]['b']for t in pair]
            if not all(t['enemies']and t['enemies'][0]['kind']==r['target'] and valid(t['enemies'][0]) for t in (a,b)):continue
            menus=list(map(curve,[t['nodes']for t in pair]))
            # Outstanding progress relative to common remaining enemy HP. A demand is
            # (damage to checkpoint, actual incoming) not a license to substitute actions.
            hp=[t['enemies'][0]['hp']for t in (a,b)]
            inc=[pressure(t)for t in (a,b)]
            if hp[0]==hp[1]and inc[0]==inc[1]:continue
            for offset in (0,3,6,9,12,-3,-6):
                checkpoint=max(1,min(hp)-offset)
                needs=[(max(0,x-checkpoint),attack)for x,attack in zip(hp,inc)]
                if needs[0]==needs[1]:continue
                def minimum(menu,d):
                    dmg,attack=d
                    return min(([cost+max(0,attack-guard),word,damage,guard,cost]for damage,guard,cost,word in menu if damage>=dmg),default=None)
                C=[minimum(m,d)for m in menus for d in needs]
                feasible=[c is not None for c in C]
                tag='complete'if all(feasible)else 'flip'if feasible[0]!=feasible[2] or feasible[1]!=feasible[3]else None
                if not tag or tag in known:continue
                # Native HP subtraction measured at D, with gross ledger saved separately below.
                now=b['hp']-a['hp']
                out.append(dict(type=tag,root=p.stem,k=r['id'],w=w,checkpoint=checkpoint,needs=needs,C=C,
                                now=now,parts=split([v[0]for v in C],now)if all(feasible)else None))
                known.add(tag);n[tag]+=1
            if len(known)==2:break
    print('rectangles',n)
    save(W/'review/rectangles.gz',out)
def p4():
    import review12 as rr
    arms='KB_120_full noP4_120_full KA_120_full'.split()
    records=[];diffs=[];stats={};groups={}
    used={i for key,i,n in read(W/'models/KB_120_full/used.gz')['aux']if key=='P' and n>0}
    for g in ('train','dev'):
        names,data=rr.data('pairs',g)
        roots=read(W/f'p4_{g}.gz')
        for i,r in enumerate(roots):
            k=r['root'];s=names[2*i:2*i+2]
            assert all(x[3]==k for x in s)and [x[-1]for x in s]==[0,1]
            aa=[]
            for j,(side,(addr,samples))in enumerate(zip('ab',r['trials'])):
                weights=[]
                for world,key,arrived,value,action in samples:
                    records.append(dict(root=k,donor=r['donor'],split=g,kind=r['kind'],contract=sig([r['contract'],r['target']]),
                        design='paired',side=side,action=sig(r['a'][j]),world=key,weight=.125,feasible=int(value is not None),
                        value='NA'if value is None else value,arrived=int(arrived)))
                    weights.append([int(value!=None),value or 0,(value or 0)**2])
                aa.append(np.mean(weights,0))
            d=aa[0]-aa[1]
            assert np.array_equal(d,r['delta'])
            diffs.append(dict(root=k,dp=d[0],dm1=d[1],dm2=d[2],used=int(g=='train'and {2*i,2*i+1}<=used)))
        if g!='dev':continue
        y=np.asarray([r['delta']for r in roots]);who=[r['donor']for r in roots];typeid=np.array([r['kind']for r in roots])
        for arm in ['zero']+arms:
            with rr.torch.inference_mode():
                if arm=='zero':p=np.zeros_like(y)
                else:
                    model=rr.model(W/'models'/arm);f=rr.calc(model,data,('f',))['f'][:,0]
                    p=(f[::2]-f[1::2])*[1,20,400]
                    assert abs((p+(f[1::2]-f[::2])*[1,20,400])).max()==0
            groups[arm]=p
            stats[arm]={}
            for t in ['overall']+sorted(set(typeid)):
                keep=typeid==t if t!='overall'else np.ones(len(y),bool)
                use=(y!=0)&keep[:,None]
                stats[arm][str(t)]=dict(intervals=[interval(abs(p[keep,i]-y[keep,i]),np.asarray(who)[keep])for i in range(3)],
                  correct=((p*y>0)&use).sum(0),reverse=((p*y<0)&use).sum(0),nonzero=use.sum(0))
            print(arm,stats[arm]['overall'],flush=True)
    save(W/'review/p4_scores.gz',dict(scores=stats,predictions=groups,truth=y,roots=[r['root']for r in roots]))
    table('p4',records);table('p4_delta',diffs)
def diagnostics():
    z=defaultdict(list)
    for p in sorted((W/'proof/opportunity').glob('*')):
        x=read(p);r=x['r'];v=x['rows']
        assert len(v)==32
        a,b=([[q for q in v if q['a']==i]for i in range(2)])
        val=lambda k:sum(t[k]for t in b)/16-sum(t[k]for t in a)/16
        z[r['type']].append([p.stem,r['donor'],r['q'][0],val('hp'),val('front'),val('payment'),val('win')])
    for k,i,dp,energy,t,s in read(W/'deviations.gz'):
        u,v=[read(W/f"proof/shift/{a['key']}.gz")for a in [t,s]]
        assert all(sig(a['b'])==x['rows'][0]['board'] for a,x in [(t,u),(s,v)])
        val=lambda k:sum(a[k]for a in v['rows'])/4-sum(a[k]for a in u['rows'])/4
        z['shift'].append([k,u['r']['donor'],i,val('hp'),s['b']['hp']-t['b']['hp'],val('payment'),val('win'),dp,energy])
    metrics={}
    for k,r in z.items():
        who=[x[1]for x in r]
        metrics[k]=dict(n=len(r),hp=interval([x[3]for x in r],who),now=interval([x[4]for x in r],who),
            paid=interval([x[5]for x in r],who),win=interval([x[6]for x in r],who))
        print(k,metrics[k])
    save(W/'review/diagnostics.json',dict(data=z,stats=metrics))
if __name__=='__main__':
    for fn in sys.argv[1:]:globals()[fn]()
