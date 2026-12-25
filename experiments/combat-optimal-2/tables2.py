from reader2 import *
from decide import decision
import numpy as np
from statistics import mean
def base(i,a):
    return dict(i=i,enc=IDS[i],a=a,deck=DECKS[a])
def stats(rows,key='wall'):
    v=[u[key]*1e-6 for u in rows]
    return dict(n=len(v),total_ms=sum(v),median_ms=float(np.median(v)),p95_ms=float(np.percentile(v,95)),cpu_ms=sum(u['cpu']for u in rows)*1e-6)
def ref(d):
    return sum(map(lambda v:F(v[0]),d['layers'][d['t']-1]['v'].values()))/len(roots(d['i']))
def proof_tables():
    rr=[];op=[];levels=[];perf=[]
    for i,a in cases():
        obj=read(file(i,a));q=read(review(i,a));t=obj['t'];c=base(i,a)
        x=obj['layers'][t-1];seq=obj['layers'][:t]
        assert q['sha']==hashfile(file(i,a))
        sample={v['root']:v for v in read(OUT/f'witness/{cell(i,a)}.gz')}
        rows,den=draws(a,False,deck(a))
        for g in roots(i):
            k=rid(g);l,u,m=x['v'][k];r=sample[k]
            rr.append(dict(**c,root=k,weight=F(1,len(sample)),first=obj['first'][k],t=t,lower=l,upper=u,mass=m,status='EXACT',seed=r['seed'],native_loss=r['loss'],native_digest=r['digest'],proof=q['sha'],reader=hashfile(review(i,a))))
            for h,b,w in rows:
                v=obj['op'][k+'/'+hand(h)]
                ties=[show(path)for path,cost,left,right in v['menu']if right==v['value']]
                un=[show(path)for path,cost,left,right in v['menu']if left==v['value']!=right]
                op.append(dict(i=i,deck=DECKS[a],root=k,hand=hand(h),bag=hand(b),weight=F(w,den),joint=F(w,den*len(sample)),t=t,lower=v['value'],upper=v['value'],pick=show(v['pick']),paid=v['c'],future=F(v['value'])-v['c'],proven='|'.join(ties),possible='|'.join(un),segments=len(v['menu'])))
        for v in obj['layers']:
            total=F(0);mx=0
            for k,(l,u,m)in v['v'].items():
                total+=F(m);mx=max(mx,math.inf if u=='inf'else F(u)-F(l))
            ext=dict(zip('segments hits hands cut legal merge evaluated extra intent states templates'.split(),v['stats'],strict=True))
            levels.append(dict(**c,t=v['t'],closed=ok(v),max_width=mx,mean_mass=total/len(sample),**ext,bits=v['bits'],cpu_ns=v['cpu'],wall_ns=v['wall'],inner_ns=v['ns'],worker_peak=v['peak'],host_peak=v['hostPeak'],bounds_by_root=json.dumps(v['v'],separators=(',',':'))))
        d6=obj['layers'][5];s=d6['stats']
        perf.append(dict(**c,first=t,states6=s[9],hands6=s[2],extra6=s[7],evaluated6=s[6],inner6_ms=d6['ns']/1e6,final_states=x['stats'][9],bits=x['bits'],final_ms=x['ns']/1e6,through_closed_ms=sum(v['ns'] for v in seq)/1e6,cpu_ms=sum(v['cpu']for v in seq)/1e6,wall_ms=sum(v['wall']for v in seq)/1e6,peak=max(v['peak']for v in seq),witness=q['witness'],reveal=q['reveals'],extract_wall_ms=obj['build']['wall']/1e6,reader_edges=q['reader']['counts'][1],reader_ms=q['reader']['wall']/1e6,reader_peak=q['reader']['peak'],policy_check_ms=q['wall']/1e6))
    print('proofs',len(rr),len(op),len(levels),sum(bool(x['possible'])for x in op),flush=True)
    for name,v in zip(['ROOTS','OPENING','DEPTH','PERF'],[rr,op,levels,perf]):table(name,v)
def ci(arr):
    return np.percentile(arr,[2.5,97.5]).tolist()
def choice_tables():
    dec=[];marg=[]
    for i in range(8):
        g=len(roots(i));n=math.ceil((128 if i in (0,7)else 32)/g)
        rng=np.random.default_rng(89223+i)
        idx=np.arange(g)[None,:,None]*n+rng.integers(0,n,(5000,g,n))
        for ii,a in cases():
            if i!=ii:continue
            v=ref(read(file(i,a)));c=base(i,a);data=read(decision(i,a))
            if a==0:v0=v;orig={};masters=None
            delta=v0-v;row=dict(**c,V0=v0,V1=v,base=float(v0),val=float(v),gain=delta,dStar=float(delta),width=0,roots=g,per=n,pairs=n*g)
            for arm in ['P','W']:
                r=sorted((j for j in data if j['arm']==arm),key=lambda y:(y['root'],y['master']))
                x=[(y['root'],y['master'])for y in r]
                if masters is None:masters=x
                assert x==masters and len(r)==g*n and len(set(x))==len(x)
                assert set(Counter(k for k,m in x).values())=={n}
                y=np.array([b['loss']for b in r]);d=int(sum(1-b['win']for b in r));assert not d or i==7
                lo,hi=ci(y[idx].mean((1,2)))
                z=[p for j in r for p in j['log']];miss=[p for p in z if p['hit']=='miss']
                assert all(p['hi']==p['lo']and p['hit']in ('opt','miss')for p in z)
                total=sum((F(p['lo'])for p in z),F(0))
                sol=[p for p in z if p['pool']=='opt'];err=[p for p in sol if p['hit']=='miss']
                picked=[p for p in sol if p['selection'] and p['selection'][1]=='opt']
                dec.append(dict(**c,arm=arm,n=len(r),death=d,mean=y.mean(),low=lo,high=hi,V=float(v),gap=''if d else y.mean()-float(v),gap_low=''if d else lo-float(v),gap_high=''if d else hi-float(v),scope='observed_until_death_or_win'if d else 'sample_complete',segments=len(z),miss=len(miss),miss_per_fight=len(miss)/len(r),cost_per_miss=float(total/len(miss))if miss else '',q_per_fight=float(total/len(r)),pool_opt=len(sol),pool_miss=sum(p['pool']=='miss' and p['selection'] is not None for p in z),pool_unknown=sum(p['pool']=='unknown' or (p['pool']=='miss' and p['selection'] is None) for p in z),no_options=sum(p['pool']=='none'for p in z),unselected=sum(p['selection'] is None for p in z),miss_with_pool_miss=sum(p['pool']=='miss'and p['selection'] is not None for p in miss),miss_unaligned=sum(p['pool']!='opt'and p['selection'] is None for p in miss),selected_opt=len(picked),selected_opt_realized=sum(p['hit']=='opt'for p in picked),opt_available_missed=len(err),selected_mismatch=sum(bool(p['selection']and not p['selection'][2])for p in z),first_miss=sum(j['log'][0]['hit']=='miss'for j in r),tie_unresolved=sum(p['unknown']for p in z)))
                if a==0:orig[arm]=y
                else:
                    b=orig[arm]-y;p=b.mean();lower,upper=ci(b[idx].mean((1,2)))
                    z0=float(delta)
                    row.update({key.replace('@',arm):val for key,val in zip('@0 @1 d@ d@_low d@_high J@ J@_low J@_high reverse@'.split(),[orig[arm].mean(),y.mean(),p,lower,upper,z0-p,z0-upper,z0-lower,int(delta>0 and upper<0 or delta<0 and lower>0)])})
            if a:marg.append(row)
    print('decisions',len(dec),len(marg),sum(x['segments']for x in dec),flush=True)
    table('MARGINAL',marg);table('DECISIONS',dec)
def timing(tag):
    data=read(K/f'timing/{tag}/serial.json')
    out=[]
    for a in range(13):
        t=read(file(0,a))['t']
        for m,depth in sorted(set([(1,6),(2,6),(1,t)])):
            r=[x for x in data if (x['a'],x['mode'],x['t'])==(a,m,depth)]
            out.append(dict(deck=DECKS[a],mode=m,t=depth,**stats(r),inner_median_ms=stats(r,'ns')['median_ms'],states=r[0]['stats'][9],evaluated=r[0]['stats'][6]))
    table('SERIAL',out)
    f=read(K/f'timing/{tag}/online.json');out=[]
    for arm in ['Exact','P','W']:
        r=[x for x in f if x['arm']==arm]
        out.append(dict(arm=arm,stage='fight',**stats(r)))
        if arm=='Exact':
            for stage,u in [('first',[x['parts'][0]for x in r]),('later',[y for x in r for y in x['parts'][1:]])]:
                out.append(dict(arm=arm,stage=stage,**stats(u)))
    table('ONLINE',out)
if __name__=='__main__':proof_tables();choice_tables();timing('s1')
