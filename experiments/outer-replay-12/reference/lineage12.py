"""RP3/4 H inventory. Read only. No native workers. Python 3.10+."""
from pathlib import Path
from collections import Counter
import csv, gzip, json, hashlib, argparse
from statistics import median

def trace(rows,x,mode):
    # Main parent only. A donor affects choices after the cut.
    if mode=='direct':
        return x['origin'] if x['origin'] is not None else x['index']
    while x['origin'] is not None:
        if mode=='act3' and x['back'][0]!=3: break
        if mode=='evolve' and x['source']!='evolve': break
        assert x['origin'] < x['index']
        x=rows[x['origin']]
    return x['index']

def collect(repo,local):
    path=repo/'experiments'
    with (local/'histcheck/pop.csv' if local else path/'outer-replay-5/results/population.csv').open(encoding='utf-8-sig') as f:
        listing=list(csv.DictReader(f))
    report=[]
    for t in listing:
        rp=int(t['rp'])
        if rp not in (3,4):continue
        root=(local/('rp3/main/owners' if rp==3 else 'histcheck') if local
              else path/f'outer-replay-{rp}/results/main/owners')
        data=(root/f"H-{t['seed']}.json.gz").read_bytes()
        assert hashlib.sha256(data).hexdigest()==t['source']
        raw=json.loads(gzip.decompress(data))['rows']
        rows={x['index']:x for x in raw if x['inside']}
        assert len(rows)==sum(x['inside'] for x in raw)
        for x in rows.values():
            if x.get('lineage'): assert x['lineage']['parent']==x['origin']
            if x['origin'] is not None: assert x['origin'] in rows and x['origin']<x['index'] and x.get('back')
        entries=[x for x in rows.values() if x.get('public') and x['status'] in ('Death','Victory')]
        assert len(entries)==int(t['entrances']) and sum(len(x['marks'])>=2 for x in entries)==int(t['late'])
        for level in (1,2):
            z=[x for x in entries if len(x['marks'])>=level]
            rec=dict(rp=rp,world=t['seed'],boss=level,n=len(z),evolved=sum(x['source']=='evolve' for x in z))
            for mode in ['direct','evolve','act3']:
                c=Counter(trace(rows,x,mode) for x in z)
                rec[mode+'_groups']=len(c)
                rec[mode+'_top1']=sum(i for k,i in c.most_common(1))
                rec[mode+'_top3']=sum(i for k,i in c.most_common(3))
                rec[mode+'_eff']=round(len(z)**2/sum(i*i for i in c.values()),3) if z else 0
            report.append(rec)
    return report

def summary(data):
    for j in (1,2):
        a=[r for r in data if r['boss']==j and r['n']]
        print('boss',j,'worlds',len(a),'entries',sum(r['n'] for r in a),'evolve',sum(r['evolved'] for r in a))
        for m in ('direct','evolve','act3'):
            print(m,'within-world sums groups,top1,top3; median effective',
                  *(sum(r[m+'_'+k] for r in a) for k in ('groups','top1','top3')),median(r[m+'_eff'] for r in a))
if __name__=='__main__':
    if not __debug__: raise ValueError('Use Python without -O')
    p=argparse.ArgumentParser()
    p.add_argument('--repo',type=Path,default=Path('.'))
    p.add_argument('--local-fixture',type=Path)
    p.add_argument('--csv',type=Path)
    a=p.parse_args()
    d=collect(a.repo,a.local_fixture)
    summary(d)
    if a.csv:
        with a.csv.open('x',newline='',encoding='utf8') as f:
            w=csv.DictWriter(f,fieldnames=d[0])
            w.writeheader()
            w.writerows(d)
