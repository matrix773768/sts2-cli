"""Independent statistical reader. Inputs are the sealed roster, verified native
settlements and complete resident clock diaries. Never loads a game or a controller."""
from pathlib import Path
from collections import defaultdict,Counter
from statistics import fmean,median
from math import ceil
import sys,csv,gzip,json,os,hashlib
import numpy as np
X=Path(__file__).resolve().parent
R=X.parents[1];D=R/'docs'/X.name
W=R.parent/X.name
H=R.parent/'sts2-assets/experiment-logs'/X.name/'run01'
HARD=('1Elite','1Boss','2Elite','2Boss')
CELLS=tuple(a+k for a in '12' for k in ('Weak','Normal','Elite','Boss'))
def load(p):
    b=p.read_bytes()
    return json.loads(gzip.decompress(b)if p.suffix=='.gz'else b)
def read(k):return list(csv.DictReader((D/(k+'.csv')).open(encoding='utf-8-sig')))
def table(key,rows):
    assert not os.getenv('F7_SPACE')and rows
    with (D/(key+'.csv')).open('x',encoding='utf8',newline='')as f:
        fp=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        fp.writeheader();fp.writerows(rows)
def quantile(values,p):
    return sorted(values)[max(0,ceil(len(values)*p)-1)]
def distribution(x):
    return dict(n=len(x),total=sum(x),mean=fmean(x),median=median(x),p95=quantile(x,.95),maximum=max(x))
def logs(labels,group,arms,roster):
    clocks={};order=[];items=[]
    for d,l in enumerate(labels):
        diary=load(H/'matches'/l/'order.json')
        assert diary['group']==group and diary['arms']==arms and diary['reverse']==bool(d)
        assert len(diary['order'])==len(arms)*len(roster)
        for step,(n,i,m,beg,total,z)in enumerate(diary['order']):
            assert n==step and roster[z[0]][0]==i and z[1]==m
            if not d:order.append((i,m))
            else:assert order[-1-n]==(i,m)
            assert (l,z[0],m)not in clocks
            # Read exact ns below. Do not round the clocks to the compact diary display.
            clocks[l,z[0],m]=(z[2],z[3])
            items.append((l,i,z[0],m,beg,total))
    return clocks
def rows_at(names,group,arms,folder):
    roster={r['id']:(i,r,b)for i,(r,b)in enumerate(load(H/(group+'.gz')))}
    clocks=logs(names,group,arms,roster)
    review={}
    for p in sorted((H/'jobs').glob(folder+'_*.json')):
        result=load(p);assert result['reverse']==names[1]
        for v in result['results']:
            key=(v['id'],v['mode']);assert key not in review and v['origin']==names[0]
            review[key]=v
    assert len(review)==len(roster)*len(arms)
    rows=[]
    for id,(i,r,b)in roster.items():
        for m in arms:
            p=review[id,m]
            methods=[];seconds=[];ref=[]
            for t in names:
                z=load(W/t/m/(id+'.gz'));assert z['case']==r and z['b']==b and not z.get('offline')
                if 'control'in z:
                    a=z['control'];ns=a['whole'];hp=a['settled'];win=a['won'];method=a.get('backend','P')
                    assert a['drink']==p['drink']and a['discard']==p['discard']and a['paid']==p['paid']
                    ref.append(a['proof_time'])
                else:
                    a=z['result'];ns=a['outer7'];s=a['world']['settled'][0]
                    hp=s['hp'];win=s['win'];method='nativeF7'
                    assert abs(a['wall']*1.e9-ns)<.5 and a['inner7']<=a['wall']
                    ref.append(0)
                assert ns>0 and hp==p['hp']==clocks[t,id,m][1] and bool(win)==(hp>0)
                assert abs(clocks[t,id,m][0]-ns/1.e9)<=.000051
                seconds.append(ns);methods.append(method)
            assert len(set(methods))==1
            stats=p['metrics']
            rows.append(dict(id=id,donor=r['donor'],cell=r['cell'],enc=b['enc'],floor=b['floor'],entry=b['entry'],
              arm=m,backend=methods[0],hp=p['hp'],win=int(p['hp']>0),drink=p['drink'],discard=p['discard'],paid=p['paid'],
              actions=p['n'],proof=p['proof'],firstNs=seconds[0],secondNs=seconds[1],verificationNs=sum(ref),status='verified',
              roots=stats.get('roots',0),edits=stats.get('edits',0),confirmed=stats.get('confirmed',0),flips=stats.get('switched',0),
              cap=stats.get('unresolved',0)))
        if i%60==0:print('verified',i,flush=True)
    return rows
def cost(data,roster,arms):
    rows=[]
    for scope in ('all','hard','other'):
        names=[k for k,c in roster.items()if scope=='all'or (c in HARD)==(scope=='hard')]
        for group in ('firstNs','secondNs','both'):
            orders=['firstNs','secondNs']if group=='both'else [group]
            def sec(m):return [data[k,m][s]/1.e9 for k in names for s in orders]
            p=sec('P');t=sec('T')
            for m in arms:
                a=sec(m);d=distribution(a)
                worst=max(range(len(a)),key=lambda j:a[j]/p[j])
                rows.append(dict(scope=scope,order=group,arm=m,**d,T=sum(a)/sum(t),P=sum(a)/sum(p),
                     maxP=a[worst]/p[worst],slowVsP=names[worst//len(orders)],which=orders[worst%len(orders)],
                     slowest=names[a.index(max(a))//len(orders)]))
    return rows
def cellwise(logs,roster,arms,pairs):
    means=[];head=[];dispatch=[]
    for c in (*CELLS,'hard','regular','all'):
        ids=[k for k,z in roster.items() if z==c or c=='all'or c=='hard'and z in HARD or c=='regular'and z not in HARD]
        assert ids
        domains=Counter(logs[k,'T']['backend']for k in ids)
        for backend,n in sorted(domains.items()):dispatch.append(dict(cell=c,backend=backend,n=n))
        for m in arms:
            a=[logs[k,m]for k in ids]
            means.append(dict(cell=c,arm=m,n=len(ids),donors=len(set(x['donor']for x in a)),hp=sum(x['hp']for x in a),
                mean=fmean(x['hp']for x in a),wins=sum(x['win']for x in a),drink=sum(x['drink']for x in a),
                discard=sum(x['discard']for x in a),paid=sum(x['paid']for x in a),unresolved=sum(x['cap']for x in a),
                technical=sum(x['status']!='verified'for x in a)))
        for m,b in pairs:
            a=[logs[k,m]for k in ids];v=[logs[k,b]for k in ids]
            delta=[x['hp']-y['hp']for x,y in zip(a,v)]
            diff=[x['win']-y['win']for x,y in zip(a,v)]
            head.append(dict(cell=c,arm=m,base=b,n=len(ids),raw=sum(delta),mean=fmean(delta),
                won=diff.count(1),lost=diff.count(-1),positive=sum(x>0 for x in delta),negative=sum(x<0 for x in delta),
                worst=min(delta),worstName=ids[delta.index(min(delta))],best=max(delta),bestName=ids[delta.index(max(delta))],
                drinks=sum(x['drink']-y['drink']for x,y in zip(a,v))))
    return means,head,dispatch
def score(rows,arms,pairs,draws=30000,seed=710065):
    hard=[r for r in rows if r['cell']in HARD]
    donors=sorted(set(t['donor']for t in hard))
    d=len(donors)
    bank=defaultdict(list)
    for r in hard:bank[r['arm'],r['cell'],r['donor']].append([r['hp'],r['win']])
    assert all(any(bank[m,c,j]for j in donors)for c in HARD for m in arms)
    state=np.zeros((d,4,len(arms),2),float)
    mask=np.zeros((d,4),int)
    for i,j in enumerate(donors):
        for g,c in enumerate(HARD):
            lengths=[len(bank[m,c,j])for m in arms]
            assert len(set(lengths))==1
            if lengths[0]:
                mask[i,g]=1
                for a,m in enumerate(arms):
                    state[i,g,a]=np.mean(bank[m,c,j],axis=0)
    def averages(w):
        counts=w@mask
        ok=counts.min(axis=1)>0
        numerator=w[ok]@state.reshape((d,-1))
        cell=numerator.reshape((-1,4,len(arms),2))/counts[ok,:,None,None]
        return cell.mean(axis=1),int(sum(~ok))
    baseline=averages(np.ones((1,d)))[0][0]
    rng=np.random.default_rng(seed)
    sampled,missed=averages(rng.multinomial(d,[1./d]*d,draws))
    omit,small=averages(1.-np.eye(d))
    assert not small
    metrics=[]
    for policy,reference in pairs:
        a=arms.index(policy);b=arms.index(reference)
        net=baseline[a]-baseline[b]
        lo,hi=np.quantile(sampled[:,a,:]-sampled[:,b,:],[.025,.975],axis=0)
        # Absolute signed HP contribution using the full, original denominators.
        points=((state[:,:,a,0]-state[:,:,b,0])/mask.sum(axis=0)).mean(axis=1)
        assert abs(float(points.sum()-net[0]))<1.e-9
        j=int(points.argmax())
        drop=omit[j,a]-omit[j,b]
        metrics.append(dict(arm=policy,base=reference,n=sum(t['arm']==policy for t in hard),
            donors=d,hp=baseline[a,0],hpBase=baseline[b,0],gain=net[0],low=lo[0],high=hi[0],
            win=baseline[a,1],winBase=baseline[b,1],won=net[1],wonLow=lo[1],wonHigh=hi[1],
            bestDonor=donors[j],contribution=points[j],noTop=drop[0],noTopWin=drop[1],draws=draws,missing=missed))
    return metrics
def main():
    plan=load(D/'FROZEN.json')['plan']
    arms=plan['arms'];pairs=plan['pairs']
    rows=rows_at(plan['rounds'],'locked',arms,plan['review'])
    data={(r['id'],r['arm']):r for r in rows};roster={r['id']:r['cell']for r in rows}
    assert len(rows)==len(data)==len(roster)*len(arms)
    totals,paired,back=cellwise(data,roster,arms,pairs)
    counts=score(rows,arms,pairs,**plan['bootstrap'])
    timing=cost(data,roster,arms)
    for arm in arms:
        table('FIGHT_'+arm,[x for x in rows if x['arm']==arm])
    table('CELL',totals);table('COMPARE',paired);table('BACKENDS',back)
    table('SCORES',counts);table('CLOCKS',timing)
    for q in counts:print(q['arm'],q['base'],*(round(q[t],4)for t in ('gain','low','high','won','noTop')))
    for q in timing:
        if q['order']=='both'and q['scope']!='other':print(q['arm'],q['scope'],*(round(q[t],3)for t in ('mean','total','T','maxP')))
if __name__=='__main__':main()
