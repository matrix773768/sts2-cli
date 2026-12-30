"""Portable lightweight accounting and optional private-archive verification."""
import sys,csv,statistics,json,hashlib,zipfile,gzip
from collections import defaultdict
from pathlib import Path
import numpy as np
home=Path(__file__).resolve().parent
root=home.parents[1]
doc=root/'docs'/home.name
assets=root.parent/'sts2-assets/experiment-logs'/home.name
run=assets/'run01'
def rows(name):
    with (doc/(name+'.csv')).open(encoding='utf8',newline='')as f:return list(csv.DictReader(f))
def check(a,b,tol=2.e-6):assert abs(float(a)-float(b))<tol,(a,b)
def digest(p):
    h=hashlib.sha256()
    with p.open('rb')as f:
        for t in iter(lambda:f.read(2**19),b''):h.update(t)
    return h.hexdigest()
def stats(data,field,item):
    by=defaultdict(list)
    for v in data:by[v['donor']].append(float(v[field]))
    assert len(data)==int(item['n'])and len(by)==int(item['worlds'])
    total,count=np.array([(sum(by[k]),len(by[k]))for k in sorted(by)]).T
    # Regenerate all cluster weights in a different representation.
    rng=np.random.default_rng(46230)
    pick=rng.choice(len(by),size=(8192,len(by)),replace=True)
    reps=np.array([np.bincount(row,minlength=len(by))for row in pick])
    means=(reps*total).sum(axis=1)/(reps*count).sum(axis=1)
    check(item['avg'],total.sum()/count.sum())
    check(item['low'],np.percentile(means,2.5));check(item['high'],np.percentile(means,97.5))
    check(item['equal'],np.mean(total/count))
def verify():
    s=rows('SOURCES')
    ids=[set(q['donor']for q in s if q['g']==z)for z in 'eth']
    assert sum(map(len,ids))==len(set.union(*ids))
    summary=rows('PREDICT');raw=rows('TARGET')
    for m in ('V0','fit','V4','V3','V4D','V2'):
        target=next(r for r in summary if (r['g'],r['scope'],r['k'],r['m'])==('h','reached','3',m))
        v=[q for q in raw if q['m']==m]
        assert len(v)==415
        for f in ('mae','bias','regret','miss','small','contribution'):
            check(target[f],statistics.mean(float(q[f])for q in v))
    d={(q['m'],q['key']):q for q in raw}
    for u in rows('UNCERTAINTY'):
        if u['g']!='h' or u['scope']!='reached'or u['m']!='V4'or u['ref']not in ('fit','V3'):continue
        delta=[dict(donor=q['donor'],diff=float(q[u['field']])-float(d[u['ref'],q['key']][u['field']]))
               for q in raw if q['m']==u['m']]
        stats(delta,'diff',u)
        print('h48',u['m'],u['ref'],u['field'],u['avg'],u['low'],u['high'])
    g=rows('GRID_CASES')
    for x in rows('GRID'):
        if x['scope']!='all'or x['k']!='3'or x['dest']!='p':continue
        z=[r for r in g if r['m']==x['m']]
        assert len(z)==63
        stats(z,'regret',x)
        for k in ('miss','abs','changed','p','proxy'):check(x[k],statistics.mean(float(v[k])for v in z))
    frontier=rows('FRONTIER');assert len(frontier)==63*4
    for x in rows('PRESSURE'):
        cols=['pick_'+m+'_'+x['scope']for m in (x['m'],'oracle')]
        assert sum(q[cols[0]]!=q[cols[1]]for q in frontier)==int(x['disagree'])
    for small,heavy,field,filter_ in [('PAIRS','BOOK','du',['m','ref','stage']),('ONLINE','CONTRAST','dhp',['m','ref'])]:
        raw=rows(heavy)
        for x in rows(small):
            pts=[q for q in raw if all(q[k]==x[k]for k in filter_)]
            stats(pts,field,x)
            if field=='du':assert all(float(q[field])==0. if q['changed']=='0'else int(q['n'])==16 for q in pts)
            if x['m']=='V4'and x['ref']=='same':print(small,x.get('stage','native'),x['n'],x['avg'],x['low'],x['high'])
    for x in rows('TIME'):
        rs=[r for r in rows('FIGHTS')if r['m']==x['m']];assert len(rs)==32
        check(x['hp'],np.mean([float(r['hp'])for r in rs]));check(x['win'],sum(int(r['win'])for r in rs))
        label=x['pass_id'];ts=[float(r[label])for r in rs]
        check(x['ms'],np.mean(ts));check(x['p95'],np.percentile(ts,95))
        assert sum(float(r['ratio'if label=='ms'else 'repeat_ratio'])>20 for r in rs)==int(x['exceed'])
    print('paired tables and timing verified')
def archive(full=False):
    meta=json.loads((run/'closed.json').read_bytes())
    path=assets/'COMBAT-CONTEXT-1-HANDOFF.zip'
    for k,f in [('handoff',path),('manifest',run/'inventory.gz')]:
        assert meta[k]['sha256']==digest(f)and meta[k]['size']==f.stat().st_size
    assert digest(run/'freeze.json')==meta['freeze']
    assert digest(doc/'REVIEW.json')==meta['review']==digest(run/'review.json')
    with zipfile.ZipFile(path)as z:
        pre='COMBAT-CONTEXT-1/'
        assert not z.testzip()
        entries=z.read(pre+'SHA256SUMS').decode().splitlines()
        assert len(entries)==len(z.namelist())-1==meta['light']
        for line in entries:
            h,k=line.split('  ',1)
            assert root in (root/k).resolve().parents and h==digest(root/k)==hashlib.sha256(z.read(pre+k)).hexdigest()
    if full:
        with gzip.open(run/'inventory.gz')as f:all_=json.load(f)
        assert len(all_)==meta['items']
        for rel,x in all_.items():
            p=(assets/rel).resolve()
            assert assets in p.parents and p.stat().st_size==x['size']and x['sha256']==digest(p)
    print('verified',meta['items'],meta['handoff'])
if __name__=='__main__':
    verify()
    if '--archive'in sys.argv:archive('--full'in sys.argv)
