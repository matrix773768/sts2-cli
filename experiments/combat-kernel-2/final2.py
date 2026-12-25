"""Closure checks on the lock, all inputs and published tables. No simulation imports."""
from reader2 import *
import shutil
docs=HERE.parents[1]/'docs/combat-kernel-2'
def run(write=False):
    decision=load(K/'confirmed.json');s=load(K/'lock.json')
    assert digest(K/'lock.json')==decision['decision']==digest(docs/'LOCK.json')
    assert digest(K/'confirmed.json')==digest(docs/'CONFIRM.json')
    assert digest(K/'lock.sha')==digest(docs/'LOCK.sha256')
    assert decision['reader']==digest(HERE/'confirm2.py')
    assert all(digest(HERE/name)==h for name,h in s['code'].items())
    assert all(digest(K/name)==h for name,h in s['evidence'].items())
    assert digest(HERE/'bcold2.py')==load(K/'certificates.json')['read']
    assert digest(HERE/'mechanism2.py')==load(K/'mechanism.json')['reader']
    assert digest(HERE/'edgeaudit2.py')==load(K/'edges/audit.json')['code']
    assert digest(K/'edges/matrix.csv')==digest(docs/'EDGE.csv')==load(K/'edges/audit.json')['csv']
    assert digest(HERE/'host2.py')==load(K/'open.json')['code']
    for b in (K/'build').glob('*/meta.json'):
        z=load(b);assert digest(W/'sts2-assets'/z['binary']['path'])==z['binary']['sha256']
        for k,h in z['modified'].items():assert digest(b.parent/'source'/k)==h
    for tag in ('fastcheck','slim','compact','view','barev'):
        p=K/tag
        for i,arm,h in load(p/'pass.json')['references']:assert digest(p/'proof'/f'{i}-{arm}.gz')==h
    for file in ('treecheck','treecheck2'):
        for tag,edges,h in load(K/(file+'.json')):
            assert digest(K/tag/'review.json')==h
            for r in load(K/tag/'review.json'):assert digest(K/tag/(r['case']+'.gz'))==r['hash']
    def rows(name):
        with (docs/(name+'.csv')).open('r',encoding='utf8')as f:return list(csv.DictReader(f))
    process={};ordered={}
    for t in rows('BATCH'):
        p=K/t['stage'];v=load(p/'review.json');cfg=load(p/'start.json')
        assert v['read']==digest(HERE/'reader2.py')and v['done']==digest(p/'done.json')
        assert v['details']==digest(p/'details.csv.gz') and not v['unresolved']
        assert not list((p/'faults').glob('*'))and not list((p/'incidents').glob('*'))
        assert v['n']==int(t['n']) and v['count']==int(t['samples'])
        receipts=list(csv.DictReader(gzip.decompress((p/'details.csv.gz').read_bytes()).decode().splitlines()))
        assert len(receipts)==v['count']
        for a in cfg['arms']:
            q,=[r for r in rows('TIMING')if r['stage']==p.name and r['arm']==a]
            data=[r for r in receipts if r['arm']==a]
            assert len(data)==int(q['entries'])*int(q['repeats'])
            for metric in ('cpu','proposal','total','generation','cwall','forward'):
                assert abs(statistics.fmean(int(x[metric])for x in data)*1e-6-float(q[metric+'_ms']))<1e-6
        ev=[e for f in (p/'processes').glob('*-live.json')for e in load(f)]
        assert all(e[2]==255 for e in ev)
        assert len({e[4]for e in ev})==cfg['workers'] and all(e[4]<6 for e in ev)
        process[p.name]=[len(ev),len(set(e[0]for e in ev))]
        if p.name in ('pilot','held'):
            ordered[p.name]=dict(collections.Counter('-'.join(x['arm']for x in receipts if int(x['i'])==i)for i in range(v['n'])))
    q,=[t for t in rows('RATIOS')if t['stage']=='held'and t['arms']==decision['arm']+'/RC'and t['metric']=='cpu']
    assert all(abs(float(q[k])-n)<1e-6 for k,n in zip(('ratio','lower','upper'),[decision['point'],*decision['ci']]))
    assert decision['confirmed']==(decision['ci'][1]<1)
    assert not list(K.rglob('*.partial'))
    assert shutil.disk_usage(K).free>70e9
    checks=dict(decision=digest(K/'confirmed.json'),reader=digest(Path(__file__)),durable={f.name:digest(f)for f in docs.glob('*.csv')},processes=process,order=ordered)
    if write:save(K/'review-final.json',checks)
    else:assert load(K/'review-final.json')==checks
    print(process,ordered)
if __name__=='__main__':run(sys.argv[1:]==['write'])
