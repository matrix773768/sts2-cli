"""No private engine/data dependencies. Reconstruct payoffs, paired intervals,
worst-case time ratios, depth arithmetic and probability conservation."""
from pathlib import Path
import csv,random,sys,math
from collections import defaultdict
from statistics import mean
from fractions import Fraction
from functools import lru_cache
@lru_cache(None)
def resamples(n):
    g=random.Random(57031)
    return [g.choices(range(n),k=n) for _ in range(10000)]
def check(d):
    assert __debug__
    def rows(tab):
        with (d/(tab+'.csv')).open(encoding='utf8') as f:return list(csv.DictReader(f))
    def same(a,b):
        assert math.isclose(float(a),float(b),abs_tol=1e-8,rel_tol=1e-10),(a,b)
    def compare(y,v):
        n=len(y)
        same(v['n'],n);same(v['gain'],mean(y))
        vals=sorted(sum(y[i] for i in s)/n for s in resamples(n))
        for name,p in [('lo',.025),('hi',.975)]:
            a=(len(vals)-1)*p;i=int(a)
            same(v[name],vals[i]+(vals[i+1]-vals[i])*(a-i))
        for key,fn in [('better',lambda z:z>0),('worse',lambda z:z<0),('tied',lambda z:z==0)]:
            same(v[key],sum(fn(q) for q in y))
    panel=rows('PANEL');runs=rows('PAID');money=rows('MEANS')
    assert len(panel)==len(set(x['donor'] for x in panel))==28
    assert len(runs)==224 and not any(a['incomplete'] for a in runs)
    native=rows('NATIVE');t=rows('TIMING')
    count=0
    for room,n in [('Normal',24),('Weak',4)]:
        donors=sorted(x['donor'] for x in panel if x['room']==room)
        assert len(donors)==n
        arms={}
        for r in money:
            if r['room']!=room:continue
            a=r['arm']
            y=[]
            for key in donors:
                cells=[x for x in runs if x['donor']==key and x['room']==room]
                assert sorted(int(x['condition']) for x in cells)==list(range(8))
                y.append(mean(int(x[a]) for x in cells));count+=8
            arms[a]=y;same(r['paid'],mean(y));same(r['runs'],n*8)
            same(r['solo'],mean(float(z['solo_ms']) for z in t if z['room']==room and z['arm']==a))
        assert len(arms)==13
        for v in rows('PAIRS'):
            if v['room']!=room:continue
            b,a=v['base'],v['test']
            compare([x-y for x,y in zip(arms[b],arms[a])],v)
            for k in [1,5]:
                same(v['over'+str(k)],sum(int(x[a])-int(x[b])>k for x in runs if x['room']==room))
    first=sorted(x['donor'] for x in panel if int(x['full']))
    assert len(first)==10 and len(native)==84
    main={(x['arm'],x['donor']):int(x['paid']) for x in native if x['wave']=='results'}
    assert len(main)==70
    for v in rows('NATIVE_AVG'):
        a=v['arm'];m=[z for z in native if z['arm']==a]
        same(v['paid'],mean(main[a,k] for k in first))
        ratios=[]
        for x in m:
            ref,=[z for z in native if z['wave']==x['wave'] and z['donor']==x['donor'] and z['arm']=='P']
            same(main[a,x['donor']],x['paid'])
            ratios.append(float(x['wall'])/float(ref['wall']))
        same(v['maximum'],max(ratios));same(v['above'],sum(x>20 for x in ratios))
    for v in rows('NATIVE_DIFF'):
        compare([main[v['base'],k]-main[v['test'],k] for k in first],v)
    for m in rows('BACKUP'):
        if m['j'] not in ('0','3'):continue
        events=[x for x in rows('BRANCHES') if x['rank']==m['rank'] and x['j']==m['j']]
        assert sum(Fraction(x['prob']) for x in events)==1
        for k in '12':
            same(m['D'+k],float(m['spent'])+sum(float(Fraction(x['prob']))*(float(x['toll'])+float(x['value'+k])) for x in events))
    for x in rows('MASS'):
        same(round(sum(float(x[v+str(j)]) for v in ['leaf','win'] for j in range(4)),5),1)
    for x in rows('CONSISTENCY'):
        assert float(x['mu'])+1e-8>=float(x['partial'])>=float(x['all'])-1e-8
    reports=rows('REPRICE')
    for x in reports:
        assert int(x['tickets'])==64 and int(x['cost'])==0
        if x['optimism']:same(x['optimism'],float(x['frozen'])-float(x['quote']))
    sampled=0
    for v in rows('MENUS_AVG'):
        n=int(v['requests']);same(n,sum(int(v[k]) for k in ('once','twice','thrice')))
        for col,key in [('nodes','total_nodes'),('edges','total_edges')]:same(float(v[col])*n,v[key])
        same(1-float(v['first_edges'])/float(v['edges']),v['repeat_edges'])
        same(1-float(v['unique'])/float(v['nodes']),v['repeats'])
        if v['role']=='all':
            sampled+=n
            runs0=[z for z in rows('SPEED') if z['room']==v['room'] and z['arm']==v['arm']]
            same(sum(float(z['plain_edges']) for z in runs0),v['total_edges'])
            assert all(float(z['shared_edges'])<=float(z['plain_edges']) and z['plain_calls']==z['shared_calls'] for z in runs0)
    assert sampled==728076
    for v in rows('SWAP_AVG'):
        group=[z for z in rows('SWAP') if z['arm']==v['arm'] and z['room']==v['room']]
        for mode in ['plain','shared']:
            same(v[mode],mean((float(z[mode+'_ab'])+float(z[mode+'_ba']))/2 for z in group))
        same(v['factor'],float(v['plain'])/float(v['shared']))
    locked={(v['rank'],v['arm']):v['paid'] for v in native if v['wave']=='results'}
    fp=rows('FAST_NATIVE')
    for v in fp:assert v['paid']==locked[v['rank'],v['arm']]
    for v in rows('FAST_NATIVE_AVG'):
        ratios=[]
        for y in fp:
            if y['arm']==v['arm']:
                p0,=[x for x in fp if x['arm']=='P' and x['rank']==y['rank'] and x['wave']==y['wave']]
                ratios.append(float(y['wall'])/float(p0['wall']))
        same(v['maximum'],max(ratios));same(v['above'],sum(x>20 for x in ratios))
    labels={(v['rank'],v['ix']):v for v in rows('LABELS')}
    for v in reports:
        if v['panel']=='eval':same(labels[v['rank'],v['ix']]['hp'],v['first'])
    return dict(menus=sampled,shared_native=len(fp),paired_hosts=len(rows('SWAP'))*2,labels=len(labels),math=count,paired=len(rows('PAIRS')),physical=len(main),native_including_repeat=len(native),
             branches=len(rows('BRANCHES')),reprice=len(reports)*64,trees=len(rows('TREE_CHECK')))
if __name__=='__main__':print(check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[2]/'docs/combat-tree-1'))
