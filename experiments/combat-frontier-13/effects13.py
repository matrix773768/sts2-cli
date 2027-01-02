"""Decision effects on the original fixed-root and historical hard panels."""
from base13 import *
import numpy as np
from statistics import mean,median
A=['Plan','H0','H16']
PAIRS=[('H16','H0'),('H0','Plan'),('H16','Plan')]
OLD=H.parents[1]/'combat-frontier-11/first'
def load(k,i):
    p=W/k/f'{i:03d}.gz';assert digest(p)==stage('done_'+k)['files'][i]
    return read(p)
def band(x):
    if not len(x):return None
    return [float(v)for v in (np.mean(x),np.median(x),np.quantile(x,.95),max(x))]
def effect(rows,names,whole):
    a,b=names
    vals=np.array([np.array(r['hp'][a])-r['hp'][b]for r in rows],float)
    delta=vals.mean(1)
    distinct=np.array([r['seq'][a]!=r['seq'][b]for r in rows])
    assert np.all(delta[~distinct]==0)
    owners,ids=np.unique([r['donor']for r in rows],return_inverse=True)
    cells=np.array([r['c']for r in rows])
    n=len(owners)
    cnt=np.random.default_rng(13078).multinomial(n,np.ones(n)/n,4000)[:,ids]
    def ratio(mask):
        x=cnt[:,mask]
        assert np.min(x.sum(1))>0
        return ((x@delta[mask])/x.sum(1),delta[mask].mean())
    def stats(v,x):return [float(x),*np.quantile(v,[.025,.975]).tolist()]
    macro=np.mean;parts=[ratio(cells==c)for c in CELLS]
    eq=stats(macro([q[0] for q in parts],0),macro([q[1] for q in parts]))
    s=np.array([r['hp'][a]for r in rows]);t=np.array([r['hp'][b]for r in rows])
    return dict(owners=n,changes=int(distinct.sum()),changed_mean=float(delta[distinct].mean()) if distinct.any()else None,
        micro=stats(*ratio(np.ones(len(rows),bool))),macro=eq,cells={c:stats(*q)for c,q in zip(CELLS,parts)},
        signs=[int((delta>0).sum()),int((delta==0).sum()),int((delta<0).sum())],
        gain=float(vals.clip(min=0).sum()),lost=float(vals.clip(max=0).sum()),rescued=int(((s>0)&(t==0)).sum()),
        thrown=int(((s==0)&(t>0)).sum()),best=int(delta.argmax()),worst=int(delta.argmin()),
        panel='battle' if whole else 'fixed')
def aggregate(rows,whole=False):
    summary={}
    for a in A:
        vals=np.array([r['hp'][a]for r in rows],float)
        summary[a]=dict(mean=float(vals.mean()),wins=int((vals>0).sum()),n=vals.size,
            cells={c:[len(g),float(np.mean(g)),int((np.array(g)>0).sum())]
                for c in CELLS for g in [[r['hp'][a]for r in rows if r['c']==c]]})
    pairs={a+'-'+b:effect(rows,(a,b),whole)for a,b in PAIRS}
    for k,v in pairs.items():print(k,v['micro'],v['macro'],v['changes'],v['signs'],v['rescued'],v['thrown'])
    for k,v in summary.items():print(k,v)
    return dict(pairs=pairs,summary=summary)
def fixed():
    j=stage('choices');out=[];summary=Counter();deltas=defaultdict(list);tim=Counter()
    for i,r,t in read(OLD/'fixed.gz'):
        y=load('ticket',i);v=load('actual',i);q=j['rows'][i]
        p=W/f'common/{i:03d}.gz';assert digest(p)==stage('common_lock')['fingerprints'][i]
        f=read(p)['arms']
        assert y['root']==t['root']==q['root']==v['root']
        val={};seq={};spent=set()
        for a in A:
            arm=v['arms'][a];seq[a]=arm['commit']
            assert seq[a]==q['words'][q['arms'][a]] and seq[a]==t['words'][arm['pick']]
            hp=[]
            for key in q['keys']:
                row,=[x for x in y['rows'] if x['side']==q['arms'][a] and x['key']==key]
                hp.append(row['hp']);assert row['win']==(row['hp']>0)
                if (key,row['side'])not in spent:
                    tim.update(seconds=row['seconds'],tickets=1);spent.add((key,row['side']))
            val[a]=hp
            summary['live_diff_common/'+a]+=f[a]['pick']!=arm['pick']
            for s in arm['decision']['steps']:
                summary['stage/'+a+'/'+str(s['job']['depth'])]+=1
                summary['c/'+a]+=s['cCount']
        assert len(spent)==len(y['rows'])
        for a,b in PAIRS+[('H16','M16'),('H16','H1'),('H16','H4')]:
            k=a+'-'+b
            for l in ('first','provisional','pick'):
                summary[k+'/'+l]+=f[a][l]!=f[b][l]
            for l in ('c','values'):
                diff=[x-y for x,y in zip(f[a][l],f[b][l])if x is not None and y is not None]
                deltas[k+'/'+l].extend(diff)
                if diff:deltas[k+'/within_'+l].extend(x-diff[0]for x in diff[1:])
            if a in A and b in A:
                g,h=(v['arms'][n]['decision']for n in (a,b))
                summary[k+'/focus']+=g.get('focus')!=h.get('focus')
        out.append(dict(i=i,id=r['id'],root=t['root'],c=r['cell'],donor=r['donor'],hp=val,seq=seq))
    result=aggregate(out)
    detail={k:[len(x),mean(x),mean(map(abs,x)),max(map(abs,x))]for k,x in deltas.items() if x}
    print(summary,detail['H16-H0/c'],tim)
    save(W/'outcome/fixed.gz',dict(rows=out,counts=summary,deltas=detail,charges=tim,**result))
def battles():
    out=[];fees=defaultdict(list);batches=defaultdict(list);ticks=defaultdict(Counter);roots=Counter()
    for i,(r,b) in enumerate(read(OLD/'panel-hard.gz')):
        group=load('whole',i);hp={};seq={}
        for a,z in group.items():
            assert z['case']==r and z['b']==b
            w=z['result']['world'];s,=w['settled'];hp[a]=[s['hp']];seq[a]=w['tape']
            assert (s['hp']>0)==s['win']
            fees[a].append(z['dt']);ticks[a].update(z['times'])
            ticks[a].update(z['result']['f11'])
            batches[a].extend(len(y[1])for y in z['prices'])
            for l in w['search_log']:
                d=l['f6'].get('result7')
                if d:
                    roots[a+'/candidate']+=1
                    roots[a+'/trial']+=len(d['steps'])
                    roots[a+'/leaves']+=sum(v['cCount']for v in d['steps'])
                    roots[a+'/recheck']+=int(len(d['steps'])>2)
        for a,c in PAIRS:
            roots[a+'-'+c+'/opening']+=seq[a][0]!=seq[c][0]
        out.append(dict(i=i,id=r['id'],donor=r['donor'],c=r['cell'],enc=b['enc'],hp=hp,seq=seq))
    result=aggregate(out,True)
    totals={a:dict(seconds=sum(fees[a]),timing=band(fees[a]),batches=band(batches[a]),meter=ticks[a])for a in A}
    print(totals,roots)
    save(W/'outcome/whole.gz',dict(rows=out,timing=totals,roots=roots,**result))
