"""Reconcile the old stopping rule and every observed time / loss checkpoint."""
from series9 import *
from collections import Counter
from statistics import mean,median
def fixed():
    eligible_rows=eligible()
    frozen={int(r['j']):r for r in csvread(LAB/'MATCHED.csv')if r['free_ev']}
    orig={int(r['j']):r for r in csvread(D/'FINAL-CERT.csv')if r['finite_certificate']=='1'}
    source={(int(r['j']),r['folder']):r for f in ['COMPARISON','ADDITIONAL','DIAGNOSTIC']
      for r in csvread(LAB/(f+'.csv'))if r['level']=='1'}
    items=[];curve=[]
    for name in ['lead','more']:
        for j in load(name+'/lock.json')['ids']:
            record=eligible_rows[j];p=OUT/f'{name}/{j}.gz';z=load(p)
            old=frozen[j];r=source[j,old['free_source']]
            seq,x=steps(record,z)
            assert x['old_U']==int(r['u1']) and x['old_at']==int(r['quote'])+int(r['reopen'])
            assert F(x['initial'])==F(r['initial_ev'])
            assert int(r['low'])==x['lower']
            before=F(old['free_ev']);after=F(x['final'])
            ref=F(orig[j]['actual'])if j in orig else None
            assert before+F(1,10**7)>=after
            n=x['tries'];reason='trials'if n>=256 else 'work'if seq[n][1]>=18000 or seq[n][2]>=576000 else 'agenda'
            base=dict(j=j,rank=record['rank'],room=record['room'],group=record['group'],early=int(x['old_at']==0 and old['free_status']=='pass'))
            items.append(dict(**base,**x,old_ev=str(before),r_ev=str(ref)if ref is not None else '',
                saved=float(before-after),vs_r=float(ref-after)if ref is not None else '',
                new_pass=int(x['new_U']<=x['lower']+2*UNIT),old_pass=int(old['free_status']=='pass'),
                full_work=seq[n][1],reason=reason,sha=hashfile(p)))
            for t in [0,1,4,16,64,80,128,256]:
                count=min(t,n);a=seq[count]
                assert a[0]==count
                curve.append(dict(**base,limit=t,tries=count,accepted=sum(v[0]<=count for v in z['edit']),
                    U=a[3],work=a[1],repair_ns=a[-1],total_ns=a[-1]+x['base_ns']))
    assert set(frozen)=={x['j'] for x in items}and len(items)==106
    table('FIXED.csv',sorted(items,key=lambda a:a['j']));table('CURVE.csv',curve)
    for group in ['all','Normal','Weak','known','early']:
        sample=[x for x in items if group=='all'or group in (x['group'],x['room'])or group=='early'and x['early']]
        print(group,len(sample),Counter(x['reason']for x in sample),'improved',sum(x['saved']>1e-7 for x in sample),
            'old/new',sum(x['old_pass']for x in sample),sum(x['new_pass']for x in sample),
            'saved',mean(x['saved']for x in sample))
        if group=='known':
            print('vs_r',mean(x['vs_r']for x in sample),Counter('win'if x['vs_r']>1e-7 else 'tie'if abs(x['vs_r'])<=1e-7 else 'loss'for x in sample))
    for limit in [0,1,4,16,64,80,128,256]:
        a=[x for x in curve if x['limit']==limit]
        print('cost',limit,round(mean(x['total_ns']for x in a)/1e6,2),round(mean(x['U']for x in a)/1e9,6),sum(x['accepted']for x in a))
    # Certify whether two reported substitutions in the frozen example shared a path.
    v=load('lead/30.gz');m=parse(v);root=m[v['verify'][10]]
    first,second=[x[2]for x in v['edit']]
    assert set(root.edges)=={first,second}and root.edges[first]==root.edges[second]==root.den//2
    assert second not in m[first].edges and first not in m[second].edges
    print('12009',root.edges,root.den)
if __name__=='__main__':fixed()
