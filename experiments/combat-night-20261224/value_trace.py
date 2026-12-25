"""Post hoc decomposition of locked results. No selection or new policy measurement.
The arms keep controlling the fight after the first different commitment.
"""
from nbase import *
from ncp import csvtext
import numpy as np
from statistics import fmean
import math
FIFO='N256m29';NET='N256m36b96';DP='N384m10'
def stages():
    d=T/'roots/late';proof=read(d/'main/second.gz')
    assert not proof['disagreement'] and proof['rows']==fh(d/'main/roots.gz')
    assert proof['proof']==fh(d/'done.gz')
    stream=read(d/'main/roots.gz');roots=read(d/'funnel.gz')
    chains=defaultdict(dict)
    for r in roots:
        assert r['arm']not in chains[r['id']]
        chains[r['id']][r['arm']]=r
    assert len(stream['W'])==7680
    summary=[];trace=[];cuts=defaultdict(list)
    names=['N256m29','N768m29','N2048m29','N2304m29','N2560m29','N2816m28']
    for pos,w in enumerate(stream['W']):
        if not w['exclusive']:continue
        rid=w['id'];raw=chains[rid]
        def one(a):
            x=stream[a][pos];t=raw[a]
            assert x['id']==rid and t['master']==x['world']==w['world']
            assert t['target']==x['hit']==x['found']and t['selected']==x['deployed']
            return x
        hits=[one(k)['hit']for k in names]
        n=one(NET);f=one(FIFO);j=one(DP)
        assert hits[-1]==1
        row=dict(root=rid,master=w['world'],cell=w['cell'],enc=w['enc'],kind=w['target_kind'],
            band=names[hits.index(1)],later_gap=int(hits!=sorted(hits)),length=raw[NET]['length'],
            common=raw[NET]['lcp'],first_same=raw[NET]['same_lead'],fifo=f['found'],m1=n['found'],joint=j['found'],
            deployed=n['deployed'],near=n['near_any'],has_c=n['has_c'],gap=n['gap'],w_win=w['w_win'],win=n['win'],
            original_near=one('P')['near_any'],fifo_near=f['near_any'],lookahead=one('N2048m29')['near_any'])
        trace.append(row)
        buckets=['all','band/'+row['band'],'net/'+str(row['m1']),'tier/'+row['kind'],
                 'overlap/'+''.join(str(row[k]) for k in ('fifo','m1','joint'))]
        if not n['found']:buckets.append('miss/'+row['kind'])
        if not one('N2048m29')['found']:buckets.append('unreached2048')
        for group in buckets:cuts[group].append(row)
    assert len(trace)==316
    for group,v in sorted(cuts.items()):
        def count(k):return sum(x[k]for x in v)
        z=[x for x in v if x['kind']=='C']
        summary.append(dict(group=group,roots=len(v),worlds=len({x['master']for x in v}),m1=count('m1'),
            fifo=count('fifo'),joint=count('joint'),deployed=count('deployed'),gap_later=count('later_gap'),
            c=len(z),c_near=sum(x['near']for x in z),c_fifo=sum(x['fifo_near']for x in z),
            c_old=sum(x['original_near']for x in z),c_2048=sum(x['lookahead']for x in z),
            first_same=count('first_same'),remaining_three_or_more=sum(x['length']-x['common']>=3 for x in v),
            w_immediate=count('w_win'),immediate=count('win')))
    return trace,summary,fh(d/'main/second.gz'),fh(d/'funnel.gz')
def first():
    proof=read(D/'FIRST-DIVERGENCE.json')
    d=T/'fixed/f5'
    assert fh(d/'switches.gz')==proof['details']and fh(d/'matrix.gz')==proof['matrix']
    index={(x['rank'],x['arm']):x for x in read(d/'matrix.gz')}
    cases=read(d/'switches.gz');pairs=set()
    groups=defaultdict(list)
    for x in cases:
        i=x['rank'];a=x['base'];b=x['test']
        assert (a,b,i) not in pairs
        pairs.add((a,b,i))
        y=index[i,a];t=index[i,b]
        assert t['master']==y['master']==x['master'] and t['tape']!=y['tape']
        assert t['end']-y['end']==x['hp']and t['win']-y['win']==x['win']and y['drink']-t['drink']==x['pot']
        common=x['base_kind']==x['test_kind']=='C'
        categories=['all'];r=dict(x)
        if common:
            delta=x['test_score']-x['base_score'];assert math.isfinite(delta)
            r.update(gap=delta,immediate=x['test_end']-x['base_end'])
            near=abs(delta)<=.5
            label='near'if near else 'over'if delta>0 else'under'
            categories+=['C','diff/'+label,'tag/'+x['tag']+'/'+label,'hp/'+('equal'if not r['immediate']else'more'if r['immediate']>0 else'less'),
                'phase/'+str(int(x['cell'][0]))+'/'+label]
        else:categories+=['other']
        for k in categories:groups[a,b,k].append(r)
    rows=[]
    for (a,b,k),g in sorted(groups.items()):
        numeric=[x for x in g if 'gap'in x]
        losses=[x for x in g if x['win']<0];saves=[x for x in g if x['win']>0]
        hp=sum(x['hp']for x in g)
        rows.append(dict(base=a,test=b,group=k,n=len(g),donors=len({x['master']for x in g}),
            both_c=len(numeric),score=fmean(x['gap']for x in numeric)if numeric else None,
            boundary_hp=fmean(x['immediate']for x in numeric)if numeric else None,
            hp=hp,per_changed=hp/len(g),per_all=hp/8192,better=sum(x['hp']>0 for x in g),worse=sum(x['hp']<0 for x in g),
            rescue=len(saves),loss=len(losses),potion=sum(x['pot']for x in g),same_lead=sum(x['same_lead']for x in g)))
        if k=='all':
            for i in range(1,8193):
                a0=index[i,a];b0=index[i,b]
                assert (a0['tape']!=b0['tape'])==((a,b,i)in pairs)
            assert hp==sum(index[i,b]['end']-index[i,a]['end']for i in range(1,8193))
    return rows,fh(D/'FIRST-DIVERGENCE.json')
def main():
    trace,front,proof,tape=stages()
    groups,firstproof=first()
    for r in front:
        if not r['group'].startswith('overlap'):print(' '.join(str(v) for v in r.values()))
    for r in groups:
        if r['group']in ('C','other','all')or r['group'].startswith(('diff/','hp/')):
            print(r['test'],r['group'],r['n'],r['hp'],r['rescue'],r['loss'],r['potion'])
    tables={k:put(D/(k+'.csv'),csvtext(rows))for k,rows in [('SUFFIX-DETAIL',trace),('SUFFIX-SUMMARY',front),('SCORE-DELTA',groups)]}
    print(put(D/'SUFFIX.json',dict(tables=tables,code=fh(Path(__file__)),source=proof,tape=tape,switches=firstproof,
        purpose='Post hoc reading of fixed choices. Budget band is the first tested FIFO run whose final candidate set has the W target. It is not a first transition index. No pooled policy and no new intervention.')))
if __name__=='__main__':main()
