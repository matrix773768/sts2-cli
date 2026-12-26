"""Pre-registered secondary comparisons, including zeros, paired deaths and retries."""
from cm2 import *
import numpy as np
from collections import defaultdict
def rows(stage,prefix=''):
    return [r for k in verified(stage)['files'] if Path(k).name.startswith(prefix)for r in read(Z2/k)]
def quant(v,p):
    return float(np.percentile(v,p,method='linear'))
def interval(pairs):
    strata=defaultdict(lambda:defaultdict(lambda:[0,0,0,0]))
    for r,a,b in pairs:
        u=strata[r['enc']][r['master']]
        u[0]+=1;u[1]+=a['loss']-b['loss'];u[2]+=a['cpu'];u[3]+=b['cpu']
    rng=np.random.Generator(np.random.PCG64(261202))
    total=np.zeros((10000,4),dtype=np.int64)
    for i,sub in sorted(strata.items()):
        arr=np.asarray([v for _,v in sorted(sub.items())],dtype=np.int64)
        n=len(sub)
        for j in range(0,10000,256):
            ix=rng.integers(0,n,(min(10000-j,256),n))
            total[j:j+len(ix)]+=arr[ix].sum(axis=1)
    dl=total[:,1]/total[:,0]
    assert np.all(total[:,2]>0)
    cpu=total[:,3]/total[:,2]
    return [quant(dl,2.5),quant(dl,97.5),quant(cpu,2.5),quant(cpu,97.5)]
def diff(name,rs,first,last,boot):
    data=[(r,r['ok'][first],r['ok'][last])for r in rs if {first,last}<=r['ok'].keys()]
    if not data:return
    gain=[a['loss']-b['loss']for r,a,b in data]
    firstcost=sum(a['cpu']for r,a,b in data);lastcost=sum(b['cpu']for r,a,b in data)
    lo,hi,cl,ch=interval(data)if boot else ['']*4
    out=dict(scope=name,base=first,candidate=last,n=len(data),masters=len(set(r['master']for r,a,b in data)),
        delta=sum(gain),mean=sum(gain)/len(data),low=lo,high=hi,cpu_ratio=lastcost/firstcost if firstcost else '',cpu_low=cl,cpu_high=ch,
        better=sum(x>0 for x in gain),equal=gain.count(0),worse=sum(x<0 for x in gain),
        rescue=sum(a['dead']and not b['dead']for r,a,b in data),lost=sum(b['dead']and not a['dead']for r,a,b in data),
        paths_changed=sum(a['tape']!=b['tape']for r,a,b in data),worst=min(gain),worst_id=data[gain.index(min(gain))][0]['id'],
        best=max(gain),best_id=data[gain.index(max(gain))][0]['id'],within5=sum(b['cpu']<=5*a['cpu']for r,a,b in data if a['cpu']),
        over10=sum(b['cpu']>=10*a['cpu']for r,a,b in data if a['cpu']),zero_base=sum(not a['cpu']for r,a,b in data))
    return out
fields='decisions requested2 requested3 depth1 depth2 depth3 calls stops stop1 stop2 stop3 aborted_ns nodes_ok width_retry batched skipped regular direct'.split()
def totals(name,rs,arm):
    data=[r['ok'][arm]for r in rs if arm in r['ok']]
    if not data:return
    costs=Counter()
    for d in data:costs.update(d.get('artifacts',{}))
    v=dict(scope=name,arm=arm,n=len(data))
    for k in ('loss','dead','steps','potions','cpu','wall'):v[k]=sum(d[k]for d in data)
    v['mean_loss']=v['loss']/len(data);v['mean_cpu_ms']=v['cpu']/1e6/len(data)
    for k in ('cpu','wall'):
        for p in (50,95,99,100):v[k+str(p)+'_ms']=quant([d[k]for d in data],p)*1e-6
    v['slowest']=max((r for r in rs if arm in r['ok']),key=lambda r:r['ok'][arm]['cpu'])['id']
    v['depth']=costs['mean_numerator']/costs['decisions']if costs['decisions']else ''
    return dict(v,**{k:costs[k]for k in fields})
def publish(domains):
    stats=[];comp=[];long=[]
    for key,rs in domains.items():
        arms=sorted(set().union(*(r['ok']for r in rs)))
        for r in rs:
            for arm in arms:
                x=r['ok'].get(arm,{})
                z=dict(cohort=key,id=r['id'],enc=r['enc'],part=r.get('part',''),room=r.get('room',''),group=r.get('group',r.get('cell','')),
                    old=r.get('old',''),admit=r.get('admit',1),arm=arm,
                    status='ok'if x else ('failed'if arm in r['fail']else 'refused'if not r.get('admit',1)else 'n/a'))
                for k in ('cpu','wall','loss','dead','potions','steps','tape'):z[k]=x.get(k,'')
                for k in fields:z[k]=x['artifacts'].get(k,0)if 'artifacts'in x else ''
                long.append(z)
        scopes=[(key,rs,True)]
        for k in ('cell','part','room','group','enc'):
            if k not in rs[0]:continue
            for val in sorted(set(r[k]for r in rs)):
                scopes.append((f'{key}-{k}-{val}',[r for r in rs if r[k]==val],k!='enc'))
        if key=='war':
            for c in (1,3):
                for enc in ORDER:scopes.append((f'war-{c}-{enc}',[r for r in rs if r['cell']==c and r['enc']==enc],False))
        for name,sub,boot in scopes:
            for arm in arms:
                v=totals(name,sub,arm)
                if v:stats.append(v)
            for a,b in [('P','w'),('P','c'),('P','plus'),('w','c'),('w','plus'),('c','plus'),('P','g6'),('plus','g6')]:
                if name=='war'and b=='g6':continue
                v=diff(name,sub,a,b,boot)
                if v:comp.append(v)
    for fn,v in [('ARMS',stats),('PAIRED',comp),('BATTLES',long)]:sheet2(D2/(fn+'.csv'),v)
    for r in stats:
        if r['scope']in domains:print(*(r[k]for k in ['scope','arm','n','mean_loss','dead','potions','cpu','depth','stops','skipped']))
    for v in comp:
        if v['scope']in domains:print(*(v[k]for k in ['scope','base','candidate','n','mean','low','high','cpu_ratio','lost','worst','worst_id','paths_changed']))
def inputs2():
    war=sorted(rows('check-war'),key=lambda r:(r['master'],r['cell']))
    assert len(war)==960 and {(r['master'],r['cell'],r['enc'])for r in war}=={(p['master'],c,p['enc'])for p in read(Z2/'battle.json')for c in (1,3)}
    for r in war:r['id']=str(r['master'])+'-'+str(r['cell'])
    ex=rows('check-extra')
    panel=[r for r in ex if 'part'in r]
    idx={x['entry']:j for j,x in enumerate(read(Z2/'selected.gz'))}
    assert len(panel)==len({r['master']for r in panel})==768
    for r in panel:r['id']='p%03d'%idx[r['entry']]
    cross=[r for r in ex if 'group'in r]
    assert len(cross)==len({r['master']for r in cross})==128
    for r in cross:r['id']=str(r['master'])
    d=dict(war=war,panel=sorted(panel,key=lambda r:r['id']),cross=sorted(cross,key=lambda r:r['id']))
    for k,rr in d.items():
        print(k,len(rr),Counter((r.get('admit',1),','.join(sorted(r['ok'])))for r in rr),Counter(a for r in rr for a in r['fail']))
    return d
if __name__=='__main__':unlock();publish(inputs2())
