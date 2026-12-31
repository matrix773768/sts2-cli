"""Development-only readout. Check original T choices and extra confirmation independently."""
from facility import *
import budgetreader as br
import math
def compare(entry,config):
    meta=entry['resource']
    word=meta['committed']
    opts=entry['options'];anchor=entry['best']
    if 'indices'not in meta:
        assert opts[anchor][0]==word
        return
    flag=config['mode']
    assert meta['mode']==flag and meta['original']==anchor
    q=meta['indices']
    penalty=lambda j,e:config['margin']+config['z']*e+.8*(opts[j][2]<0 and j!=0)
    assert len(q)==len(meta['rolls']) and len(set(q))==len(q)and q[0]==anchor
    assert all(len(z)==config['pilot']for z in meta['rolls'])
    value=0;challenger=anchor
    for k,j in enumerate(q[1:],1):
        gap,e=br.difference(meta['rolls'][k],meta['rolls'][0])
        score=gap+.28*(opts[j][1]-opts[anchor][1])-config['pilot_z']*penalty(j,e)
        br.close(meta['gain'][k-1],[gap,e,score])
        if gap>0 and score>value:challenger=j;value=score
    assert meta['challenger']==challenger
    chosen=anchor
    if meta['test']:
        left,right=meta['test'];assert len(left)==config['confirm']
        g,e=br.difference(right,left)
        x=g+.35*min(opts[challenger][1]-opts[anchor][1],0)-penalty(challenger,e)
        br.close(meta['outcome'],[g,e,x])
        if g>0 and x>0 and not config.get('shadow'):chosen=challenger
    elif challenger!=anchor:assert meta['status']=='test_gap'
    assert meta['actual']==chosen and (meta['status']=='changed')==(chosen!=anchor)
    assert opts[chosen][0]==word
def analyze(version,arms):
    details=[];aggregate=[]
    for arm in arms:
        sub=[]
        for j,r in enumerate(dev()):
            p=OUT/version/f'{arm}-{j}.gz'
            if not p.exists():continue
            c=be.read(p);y=c['result'];assert c['r']==r
            t=old('anchor/T',r)
            test=[]
            for step,_,_,_,entry in y['log']:
                br.tree(entry,step)
                if 'resource'in entry:
                    compare(entry,c['cfg']['rule'])
                    ev=entry['resource'];test.append(ev)
                    assert y['tape'][step:step+len(ev['committed'])]==ev['committed']
            changed=[v for v in test if v['status']=='changed']
            if not changed:assert t['tape']==y['tape']
            row=dict(method=arm,j=j,cell=r['cell'],won=int(y['won']),net=int(y['won'])-int(t['won']),
                     delta=y['settled']-t['settled'],elapsed=y['whole']/1.e6,cpu=y['cpu']/1.e6,drinks=y['drink'],
                     intervention=int(bool(changed)),changed=len(changed),sites=len(test),tested=sum(v.get('test')is not None for v in test),
                     dropped=sum(v['status'].endswith('_gap')for v in test),short=sum(v['status']=='short'for v in test))
            for h,k in enumerate('outer inner trigger offers divert miss enter focus pay'.split()):
                row[k]=sum(v['work'][h]for v in test)
            sub.append(row);details.append(row)
        if not sub:continue
        stats=dict(method=arm,n=len(sub),**{k:sum(v[k]for v in sub)for k in list(row)[3:]},worst=min(v['delta']for v in sub),best=max(v['delta']for v in sub))
        aggregate.append(stats)
        print(arm,len(sub),*(round(stats[k],2)for k in ('delta','net','intervention','changed','tested','sites','divert','miss','trigger','elapsed','worst','best')))
    if len(aggregate)==len(arms) and all(v['n']==47 for v in aggregate):
        save(DOC/(version.upper()+'-EPISODES.csv'),details)
        save(DOC/(version.upper()+'-TOTAL.csv'),aggregate)
if __name__=='__main__':analyze(sys.argv[1],sys.argv[2].split(',')if len(sys.argv)>2 else ['off','split','pooled','blur','flat','fixed','plain'])
