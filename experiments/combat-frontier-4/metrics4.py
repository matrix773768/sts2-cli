"""Supplementary accounting. Primary statistics and cohorts are pinned in MIGRATION."""
from cohort4 import *
from analysis4 import evidence
from collections import Counter,defaultdict
from statistics import mean,median
import numpy as np
def first(t,u):
    return next((i for i,(a,b)in enumerate(zip(t,u))if a!=b),-1)
def intervention(b,a):
    import re
    name=b['state'][1][a]
    card=re.search(r'hand_idx: (\d+)',name)
    if card:return b['state'][0]['hand'][int(card[1])]['kind']+' '+name
    return name
def sequence(y,cfg):
    log=y['log'];n=len(log)
    parts=[sum(b['time'][i]for b in log)for i in range(4)]
    timing,sim,proj,offer=parts
    code=sum(b.get('keys',0)for b in log)
    pre,renew,probe=[sum(b['ledger']['ns'][i]if 'ledger'in b else 0 for b in log)for i in range(3)]
    assert timing>=sim+proj+offer+code+pre+renew+probe
    return dict(first=log[0]['time'][0],decision=timing,sim=sim,key=code,quote=proj,menu=offer,pre=pre,renew=renew,probe=probe,
           other=timing-sim-proj-offer-code-pre-renew-probe,real=y['moves_ns'],restore=y['restore'],io=y['request']-timing-y['moves_ns']-y['restore'],
           n=n,edges=sum(q['work'][0]for q in log),leaves=sum(q['work'][1]for q in log),root=sum(len(q['rank'])for q in log),
           cut=sum(q['work'][6]for q in log),narrow=sum(q['work'][7]for q in log),endturn=sum(q['work'][5]for q in log),reuse=sum(q['work'][4]for q in log))
def main():
    ro=unpack();detail=[];uses=[];dif=[];series=[];pairs=[];donor=defaultdict(list);ratios=[];hooks=Counter()
    for j,r in enumerate(ro):
        score={};times={};raw={}
        hidden=get(W/f'shadow/{j}.gz')
        for m in arms:
            paths=[W/f'trial/{i}-{j}-{m}.gz'for i in range(2)]
            x=[get(p)for p in paths]
            y=x[0]['result'];score[m]=y['settled'];times[m]=[a['whole']for a in x];raw[m]=y
            t=get(HOST/f'proof/trial/{j}-{m}.gz')
            assert t['same']==[digest(p)for p in paths]
            if m in configs:
                flags=get(W/f'path/trial/{j}-{m}-trial.gz')['alerts']
                hooks[m]+=len(flags)
                for v in x:
                    detail.append(dict(j=j,m=m,rep=v['rep'],**sequence(v['result'],configs[m])))
            if m in ('F','R'):
                uses.append(dict(j=j,m=m,turns=y['log'][-1]['turn'],entry=y['entry'],alerts=len(flags),**evidence(y)))
            if m=='F':
                assert hidden['checks']==len(y['tape'])and hidden['tape']==y['tape']
                for a,b in zip(hidden['log'],y['log'],strict=True):
                    assert a['rank']==b['rank']and a['state']==b['state']
                    assert all(a['ledger'][k]==b['ledger'][k]for k in a['ledger']if k!='ns')
        f=raw['F'];donor[r['donor']].append((r['cell'],score))
        for m in ['R','O','A','B','T','P']:
            y=raw[m]
            i=first(f['tape'],y['tape'])
            if i<0:assert f['tape']==y['tape']and f['settled']==y['settled']
            if i>=0:
                a=f['log'][i];u,v=f['tape'][i],y['tape'][i];values={c[0]:c[2]for c in a['rank']}
                other={t[0]:t[2]for t in y['log'][i]['rank']}if m in configs else {}
                if m in configs:assert y['log'][i]['state']==a['state']
                dif.append(dict(j=j,id=r['id'],m=m,enc=str(x[0]['enc']),z=i,turn=a['turn'],hp=a['hp'],chosen=intervention(a,u),alternate=intervention(a,v),
                    gap=values.get(v,float('nan'))-values[u]if v in values else '',other_gap=other[v]-other[u]if u in other else '',
                    current=score['F'],other=score[m],delta=score['F']-score[m],pre_reads=sum(q[3]for q in a['ledger']['used']),
                    pre_effect=sum(q[3]and any(q[5])for q in a['ledger']['used'])))
        ratios.append(dict(j=j,enc=str(x[0]['enc']),cell=r['cell'],ratio=sum(times['F'])/sum(times['P']),
            single=max(a/b for a,b in zip(times['F'],times['P'])),f=mean(times['F'])/1e9,p=mean(times['P'])/1e9,
            first=f['log'][0]['time'][0]/1e9,turns=f['log'][-1]['turn'],decisions=len(f['log']),entry=f['entry'],hp=f['settled']))
    for k,g in sorted(donor.items()):
        for m in arms:
            by={c:next((r['F']-r[m]for u,r in g if c==u),'')for c in cells}
            pairs.append(dict(donor=k,m=m,n=len(g),**by,total=sum(r['F']-r[m]for u,r in g),contribution=sum((r['F']-r[m])/4/sum(z['cell']==c for z in ro) for c,r in g)))
    for m in configs:
        g=[r for r in detail if r['m']==m]
        for name in list(g[0])[3:]:
            unit='count'if name in ['n','edges','leaves','root','cut','narrow','endturn','reuse']else 's'
            values=[mean(r[name]for r in g if r['j']==j)/(1 if unit=='count'else 1e9)for j in range(len(ro))]
            series.append(dict(m=m,name=name,unit=unit,total=sum(values)if unit!='count'else int(sum(values)),mean=mean(values),median=median(values),p95=float(np.percentile(values,95)),worst=max(values),where=values.index(max(values))))
    print('alerts',hooks)
    for name,g in [('CLOCK',detail),('BREAKDOWN',series),('CHANGES',dif),('USES',uses),('DONORS',pairs),('RATIOS',ratios)]:
        table(name,g)
if __name__=='__main__':main()
