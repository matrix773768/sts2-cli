"""Pilot comparisons, precision and control variates. Menus are statistical units here."""
from collect4 import *
def stat(xs):
    x=np.array(xs)
    return dict(menus=len(x),regret=x.mean(),over1=np.mean(x>1),over5=np.mean(x>5),worst=np.mean(np.sort(x)[-int(np.ceil(.05*len(x))):]))
def measure(ms,mid,pred,truth):
    xs=np.array(pred);ys=np.array(truth)
    j=xs.argmin()
    order=np.argsort(xs,kind='stable')
    y=ys.min()
    errors=xs-ys
    a,b=np.triu_indices(len(xs),k=1)
    return dict(regret=ys[j]-y,mae=np.abs(errors).mean(),center=np.abs(errors-errors.mean()).mean(),
        gap=np.abs(errors[a]-errors[b]).mean(),best=float(ys[j]==y),top2=float(ys[order[:2]].min()==y),top4=float(ys[order[:4]].min()==y))
def aggregate(rows):
    return {**{k:np.mean([v[k] for v in rows]) for k in rows[0]},**stat([r['regret'] for r in rows])}
def target(ms,mid,i,ref,col,window=None):
    q,_,_,fee=ms[mid]['f'][i]
    if q<0:return fee
    y=ref[mid][i][3][col::2]
    return np.nan if -1 in y else fee+np.mean(y if window is None else y[:window])
def references(ms,dev):
    u,v=results('ref1'),results('ref2')
    a,b=results('x0'),results('x1')
    refs={}
    for mid in dev[:656]:
        rows=[]
        for i,(q,_,_,fee) in enumerate(ms[mid]['f']):
            y=[target(ms,mid,i,h,col) for h in [u,v] for col in [0,1]]
            for r in [b,a]:
                price,x,d,_=r[mid][i]
                y.append(fee+x/d if d else np.nan)
            rows.append([price/1000,*y])
        g,r1,o1,r2,o2,ex,bx=np.array(rows).T
        refs[mid]=dict(g=g,r1=r1,o1=o1,r2=r2,o2=o2,ex=ex,bx=bx,search=(r1+r2)/2,base=(o1+o2)/2)
    return refs
def pilot():
    ms,_,(_,dev),_=data()
    refs=references(ms,dev)
    out=[];pilotbase=results('pilotbase')
    for op in trials:
        val=results('pilot'+op)
        trials_y=[];metrics=[];g=[];offsets=[];polar=[]
        for mid,x in val.items():
            s=refs[mid]
            pred=[]
            for i,(price,_,_,ys) in x.items():
                fee=ms[mid]['f'][i][-1]
                if not ys:pred.append(fee);continue
                m=np.array(ys).reshape(-1,1 if op=='base' else 2)
                if op=='base':m=np.repeat(m,2,axis=1)
                assert np.min(m)>=0
                if len(m)==8:assert list(m[:,1])==pilotbase[mid][i][3]
                trials_y.extend(m)
                pred.append(fee+m[:,0].mean())
                offsets.append([np.var(m[:,0]),np.var(m[:,0]-m[:,1]),np.corrcoef(m.T)[0,1] if np.all(m.std(0)>0) else np.nan])
                if i==ms[mid]['g']:g.extend(m)
            if np.isfinite(s['search']).all():metrics.append(measure(ms,mid,pred,s['search']))
            polar.append(int(np.argmin(pred)!=ms[mid]['g']))
        c=costs('pilot'+op);var=np.nanmean(offsets,axis=0)
        out.append(dict(teacher=op,outer=len(m),inner=c['cfg'][1],width=c['cfg'][2],depth=c['cfg'][3],cpu1000=c['ms'],wall=c['wall'],
            ratio=c['ms']/costs('pilotbase')['ms'],saved=np.mean(np.diff(trials_y,axis=1)),savedG=np.mean(np.diff(g,axis=1)),
            sd2=var[0],delta2=var[1],corr=var[2],changed=np.mean(polar),**aggregate(metrics)))
    table('PILOT.csv',out)
    print('pilot',[(x['teacher'],*(round(x[k],4) for k in ('saved','regret','gap','sd2','delta2'))) for x in out])
    hist=votes()
    pairs=[];case=[];cv=[];preds=defaultdict(list)
    for mid,r in refs.items():
        if not all(np.isfinite(r[k]).all() for k in ('search','base')):continue
        for k in ['g','r1','o1','base']:
            preds[k+'->r2'].append(measure(ms,mid,r[k],r['r2']))
        for k in ['g','search','base']:
            if np.isfinite(r['ex']).all():preds[k+'->exact'].append(measure(ms,mid,r[k],r['ex']))
        if np.isfinite(r['bx']).all() and np.isfinite(r['ex']).all():
            gap=r['ex']-r['bx']
            pairs.append(dict(mid=mid,delta=gap.mean(),swing=np.ptp(gap),reorder=int(r['ex'][r['bx'].argmin()]>r['ex'].min()),
                  gain=r['ex'][r['bx'].argmin()]-r['ex'].min()))
        for i,(q,_,_,fee) in enumerate(ms[mid]['f']):
            if q<0:continue
            if np.isfinite(r['ex'][i]):
                case.append(dict(mid=mid,ix=i,exact=r['ex'][i],mae64=abs(r['search'][i]-r['ex'][i]),mae32=abs(r['r1'][i]-r['ex'][i])))
        for n in [4,8,16]:
            pred=[fee+(hist[q,:n].mean() if q>=0 else 0) for q,_,_,fee in ms[mid]['f']]
            if all(q<0 or hist[q,:n].min()>=0 for q,_,_,_ in ms[mid]['f']):
                preds['hist'+str(n)+'->base'].append(measure(ms,mid,pred,r['base']))
    table('EXACT.csv',pairs)
    table('PRECISION.csv',[dict(comparison=k,**aggregate(v)) for k,v in preds.items()])
    print('exact candidates',len(case),np.mean([x['mae64'] for x in case]),np.mean([x['mae32'] for x in case]),'paired menus',len(pairs),'strict changes',sum(x['reorder'] for x in pairs))
    save('pilot_quality.gz',case)
    ref=results('ref1')
    for beta in [0,.25,.4,.5,.75,1]:
        metrics=[];voters=[]
        for mid,r in refs.items():
            v=[];c=0
            for i,(q,_,_,fee) in enumerate(ms[mid]['f']):
                if q<0:v.append(fee);continue
                m=np.array(ref[mid][i][3]).reshape(-1,2)[:4]
                if m.min()<0 or hist[q,:4].min()<0:break
                v.append(fee+m[:,0].mean()+beta*(hist[q,:4].mean()-m[:,1].mean()))
                c+=int(v[-1]<fee)
            else:
                if np.isfinite(r['r2']).all():
                    metrics.append(measure(ms,mid,v,r['r2']))
                    voters.append(c)
        cv.append(dict(beta=beta,negative=sum(voters),**aggregate(metrics)))
    table('CONTROL.csv',cv)
    print('cv',[(r['beta'],round(r['gap'],4),round(r['regret'],4)) for r in cv])
if __name__=='__main__':pilot()
