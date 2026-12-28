"""Reprice the same legal actions. No model selection on these data."""
from n5_stats5 import *
from n5_support5 import signatures,key,novelty,chunk
from cold5 import reader
def collect(split,domain,seen,nov):
    part=domain+'-'+split
    meta,(l,x,y,k)=chunk(part+'/x')
    sig=signatures(l,x,y)
    rawsig=signatures(l,(x&65535),y)
    assert rawsig==sig
    reg=get(f'{split}/selection.gz')
    models={'M':'a51','B':'b51','m':'a173','b':'b173','I':'a51','i':'a173'}
    if domain=='math':models.update({'S':'standard','D':'expensive'})
    out={}
    for code,model in models.items():
        pred,m,n,_=reader('cpu1',model,part,int(code in 'Ii'))
        assert meta==m and n==sum(l>0)
        out[code]=pred
    save('quotes/'+part+'.gz',dict(signatures=sig,pred={a:p.tolist()for a,p in out.items()}))
    idx=0;stats=[];cal=[];ali=[];allrows=[];mix=Counter()
    for root,(act,w,entry,j,room,m,z)in enumerate(meta):
        n=len(z);sl=slice(idx,idx+n);h=k[sl]
        a=[nov(int(x))for x in h[:,0]]
        sets=[sorted({key(u) for v in a for u in v[jj]})for jj in (0,1)]
        for size,vs in enumerate(sets,2):
            for name in vs:mix[act,size,name]+=1
        repeats=[v in seen for v in sig[sl]]
        if act:
            pt=reg['ref'][str(entry)][j];loc=pt['j'];enc=pt['enc']
        else:
            loc=entry;enc=(reg['normal']+reg['weak'])[entry]['enc']
        tag=dict(split=split,act=act,world=w,entry=loc,pos=entry,j=j,root=root,room=room,enc=enc,m=m,n=n,
                 pair=bool(sets[0]),triple=bool(sets[1]),repeat=any(repeats),repeated=sum(repeats),
                 hole=int(h[:,1].sum()),defined=int(h[:,2].sum()))
        allrows.append(dict(tag,novel=sets,flags=h[:,0].tolist(),name=part))
        fee=np.array([r[1]for r in z])
        pay=np.array([r[5]for r in z])+fee[:,None]
        death=np.array([r[6]for r in z])if act else np.zeros_like(pay)
        stop=np.array([bool(r[3])for r in z]);score=(pay+128*death).mean(1)
        for u,v in combinations(range(n),2):
            if sig[idx+u] and sig[idx+u]==sig[idx+v]:
                diff=(pay[u]-fee[u])-(pay[v]-fee[v])
                risk=death[u]-death[v]
                ali.append(dict(tag,u=u,v=v,delta=fmt(diff.mean()),risk=fmt(risk.mean()),diff=int((diff!=0).sum()),discord=int((risk!=0).sum())))
        for code in ['N'if act else'G']+list(out):
            if code=='N':
                order=np.arange(n);p=None
            else:
                if code=='G':
                    p=np.array([r[2]for r in z])-fee;risk=np.zeros(n)
                else:
                    p,risk=out[code][sl].T.copy()
                    assert not p[stop].any()and not risk[stop].any()
                    risk+=np.array([r[4]for r in z])
                total=fee+p+128*risk;order=np.argsort(total,kind='stable')
            result=tworef(pay,death,order)
            if p is not None:
                pmae=abs(fee+p-pay.mean(1))[~stop]
                iu,iv=np.triu_indices(n,1)
                d=score[iu]-score[iv];e=total[iu]-total[iv];neq=d!=0
                comp=(np.sign(d)*np.sign(e))[neq]
                result.update(mae=fmt(pmae.mean())if len(pmae)else None,
                    dmae=fmt(abs(d-e).mean()),order=fmt(.5+.5*comp.mean())if len(comp)else None)
                if act:
                    brier=((risk[:,None]-death)**2).mean(1)
                    result.update(brier=fmt(brier.mean()))
                    for u in range(n):
                        cal.append(dict(split=split,act=act,model=code,world=w,entry=loc,bucket=min(4,int(risk[u]*5)),
                            pred=fmt(risk[u]),actual=fmt(death[u].mean()),brier=fmt(brier[u]),terminal=int(stop[u])))
            stats.append(dict(tag,model=code,**result))
        idx+=n
    assert idx==len(sig)
    return stats,cal,ali,allrows,[dict(split=split,act=a,arity=b,combo=h,roots=n)for (a,b,h),n in sorted(mix.items())]
def summarize():
    seen=set(get('fit-signatures.gz'));nov=novelty()
    stats=[];cal=[];ali=[];allrows=[];mix=[]
    for split in SPLITS:
        for domain in ('math','native'):
            for a,b in zip((stats,cal,ali,allrows,mix),collect(split,domain,seen,nov)):a.extend(b)
    save('quotes/summary.gz',dict(stats=stats,cal=cal,ali=ali,rows=allrows,mix=mix))
    print(len(stats),len(ali),sum(abs(v['delta'])>5 or v['discord']>0 for v in ali),len(mix))
    return stats,cal,ali,allrows,mix
def slices(act,g):
    yield 'all',g
    if not act:
        for name in ['Weak','Normal']:yield name,[r for r in g if r['room']==name]
    for name in ['pair','triple','repeat']:yield name,[r for r in g if r[name]]
    yield 'fresh',[r for r in g if not r['repeat']]
    yield 'risk',[r for r in g if r['room']in ('Elite','Boss')]
    yield 'extra',[r for r in g if r['n']<r['m']]
def compute(stats,cal,ali,allrows,mix):
    rank=[];paired=[];worst=[];calib=[];sizes=[]
    table('UNSEEN.csv',mix)
    for split,rows in splitlist(stats):
        for (act,),g in groups(rows,'act').items():
            for domain,subset in slices(act,g):
                if not subset or split!='both'and domain not in ('Normal','Weak','all'):continue
                by={k:s for (k,),s in groups(subset,'model').items()}
                y=by['M'];init=dict(split=split,act=act,slice=domain)
                sizes.append(dict(init,**ids(y),choices=sum(a['n']for a in y),available=sum(a['m']for a in y),
                    n3=sum(a['n']>=3 for a in y),n5=sum(a['n']>=5 for a in y),flip=sum(a['flip']for a in y),
                    repeat=sum(a['repeated']for a in y),unknown=sum(a['hole']for a in y),defined=sum(a['defined']for a in y)))
                for code,z in by.items():
                    d=stat(z,'regret','loss','severe','safer','mae','dmae','order','hit1','hit3','hit5','brier','delta','swing')
                    rank.append(dict(init,model=code,**ids(z),**d,**{t:sum(a[t]for a in z)for t in ['alive','bad','reversed','saved','danger']},
                        worst=max(a['regret']for a in z)))
                    if split=='both'and domain=='all':
                        for r in sorted(z,key=lambda a:-a['regret'])[:3]:worst.append(r)
                ctrl='N'if act else'G'
                for old,new in [(ctrl,'M'),(ctrl,'m'),(ctrl*2,'Mm'),('B','M'),('b','m'),('Bb','Mm'),('Ii','Mm')]+([('S','D')]if not act else[]):
                    comp=[]
                    for a,b in zip(old,new):
                        for r,t in zip(by[a],by[b],strict=True):
                            assert r['root']==t['root'] and r['world']==t['world']
                            comp.append(dict(r,gain=r['regret']-t['regret']))
                    paired.append(dict(init,old=old,new=new,**ci(comp)))
    for (act,model,bucket),a in groups(cal,'act','model','bucket').items():
        calib.append(dict(act=act,model=model,bucket=bucket,n=len(a),term=sum(x['terminal']for x in a),
            **{k:means([x[k]for x in a])for k in ['pred','actual','brier']}))
    for name,z in [('RANK',rank),('RANK-PAIR',paired),('WORST',worst),('BINS',calib),('MENUS',sizes)]:table(name+'.csv',z)
    if ali:table('ALIAS.csv',ali)
    for v in rank:
        if v['split']=='both'and v['slice']=='all'and v['model']in 'MNGBSD':
            print(*(v[k]for k in ['act','model','roots','regret','mae','hit1','brier','reversed','saved']))
if __name__=='__main__':compute(*summarize())
