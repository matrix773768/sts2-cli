"""Paired analysis at fixed checkpoints, with retention on identical items and matched initial failures."""
from lesson5 import *
from lab import table,readtab
def ix(data):
    c=data[0]
    return {(k,v):np.asarray([j for j,t in enumerate(c)if t[:2]==[k,v]]).reshape(-1,8)for k,v in sorted({tuple(t[:2])for t in c})}
def checkrows(t):
    rec=js(t/'done.json');assert len(rec)==len(STAGES)
    scores=[]
    for s,j in zip(STAGES,rec):
        assert s==j['step']and fh(t/f'{s}.pt')==j['weights']==js(t/f'{s}.json')['sha']
        assert fh(t/f'{s}.npz')==j['hash']
        scores.append(get_np(t/f'{s}.npz'))
    return scores
def gather_info(seeds,whole):
    data,ids=validate();c,p,x,y=data
    groups=ix(data)
    curves=[];detail=[];deltas=[];losses=[];ledger=[];info={};threshold=[]
    for s in seeds:
        for arm in ROUTES:
            t=Y/f'{arm}-{s}'
            if not (t/'done.json').exists():
                assert not whole,(s,arm)
                continue
            z=checkrows(t)
            assert js(t/'identity.json')['plan']==fh('five-lock.json')
            corr=np.stack([q['correct']for q in z])
            info[arm,s]=corr
            assert corr.shape==(len(STAGES),len(c))
            p0={int(j.stem):js(j)for j in t.glob('*.json')if j.stem.isdigit()}
            chain=[];step=STAGES[-1]
            while step:
                r=p0[step];chain.append(r);step=r['from_step']
            all_time=sum(r['seconds']for r in chain)
            exposed=sum(int(k)*v for r in chain for k,v in r['n'].items())
            count=sum(sum(r['n'].values())for r in chain)
            assert count==STAGES[-1]
            ledger.append(dict(seed=s,arm=arm,train_s=all_time,query_s=sum(r['seconds']for r in js(t/'done.json')),steps=count,private_new=count*48,old=count*16 if arm=='review'else 0,repeated=count*16 if arm=='repeat'else 0,paired_inputs=exposed*48,extra_inputs=exposed*16 if arm in ('review','repeat')else 0,mem=max(r['memory']for r in chain)))
            for (k,tag),indexes in groups.items():
                common=dict(seed=s,arm=arm,k=k,topic=tag)
                stage=corr[:,indexes]
                total=indexes.size
                points=stage.mean((1,2))
                passed=next((j for j,v in zip(STAGES,points)if v>=.60),'NA')
                threshold.append(dict(**common,base=points[0],last=points[-1],mean=points.mean(),reach60=passed))
                for i,(n,r)in enumerate(zip(STAGES,z)):
                    values=stage[i]
                    curves.append(dict(**common,step=n,new=n*48,n=total,fit=r['fit'][indexes].sum(),ok=values.sum(),rate=values.mean(),normal=r['regular'][indexes].sum(),wide=r['large'][indexes].sum(),count=r['n'][indexes].sum()))
                    for row,v in zip(indexes,values):
                        detail.append(dict(**common,step=n,form=c[row[0]][2],n=len(v),ok=v.sum()))
                for a,b in [(j,j+1)for j in range(len(STAGES)-1)]+[(0,len(STAGES)-1)]:
                    f=stage[a];l=stage[b];allgood=stage[a:b+1].all(0)
                    losses.append(dict(**common,n=total,start=STAGES[a],end=STAGES[b],was=f.sum(),now=l.sum(),persist=(f&l).sum(),lost=(f&~l).sum(),gain=(l&~f).sum(),miss=(~f&~l).sum(),always=allgood.sum(),recovered=(f&l&~allgood).sum()))
    for arm in ROUTES:
        a=[info[arm,s]for s in seeds if (arm,s)in info]
        if len(a):
            print(arm,len(a),np.array(a)[:,:,groups[5,'newgap']].mean((0,2,3)).round(4))
    if not whole:return
    for s in seeds:
        for arm in ['review','repeat']:assert np.array_equal(info[arm,s][0],info['late',s][0])
    table('five-ledger',ledger);table('five-curve',curves);table('five-retention',losses);table('five-template',detail);table('five-threshold',threshold)
    loo=[];boot=[]
    for a,b in [('late','init'),('late','short'),('wide','late'),('review','repeat'),('review','late'),('short','init')]:
        for (k,v),g in groups.items():
            u=np.stack([info[a,s][:,g]for s in seeds]);w=np.stack([info[b,s][:,g]for s in seeds])
            base=(~u[:,0]&~w[:,0])
            head=dict(k=k,topic=v,trial=a,ref=b)
            for j,n in enumerate(STAGES):
                rx=u[:,j].astype(np.int32);ry=w[:,j].astype(np.int32)
                z=rx-ry
                for h,l in enumerate(seeds):
                    deltas.append(dict(**head,dose=n,seed=l,n=z[h].size,a=rx[h].sum(),b=ry[h].sum(),gain=(z[h]>0).sum(),loss=(z[h]<0).sum(),delta=z[h].mean(),common_miss=base[h].sum(),common_a=rx[h][base[h]].sum(),common_b=ry[h][base[h]].sum()))
                if (k,v)not in [(5,'newgap'),(4,'oldgap')]or n not in (0,64,4096):continue
                gen=np.random.default_rng(954235);num=len(g)
                d=z.mean(0)
                family=d.mean(1)[gen.integers(num,size=(5000,num))].mean(1)
                world=d[np.arange(num)[None,:,None],gen.integers(8,size=(5000,num,8))].mean((1,2))
                direction=z.mean((1,2))
                boot.append(dict(**head,dose=n,delta=d.mean(),low=np.percentile(world,2.5),high=np.percentile(world,97.5),class_low=np.percentile(family,2.5),class_high=np.percentile(family,97.5),positive=(direction>0).sum(),minimum=direction.min(),maximum=direction.max()))
                for j0,l in enumerate(g):
                    loo.append(dict(**head,dose=n,form=c[l[0]][2],difference=np.delete(d,j0,0).mean()))
    table('five-paired',deltas);table('five-drop',loo);table('five-intervals',boot)
    put('five-results.json',dict(lock=fh('five-lock.json'),seeds=seeds,conditions=len(curves),states=sum(r['private_new']for r in ledger),answers=len(c)*len(STAGES)*len(info)))
if __name__=='__main__':
    with job('five-stat-'+sys.argv[1]):gather_info([int(s)for s in sys.argv[2:]]or list(IDS),sys.argv[1]=='final')
