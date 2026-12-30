"""Read-only results check, independent of the current branch and engine modules."""
from pathlib import Path
import hashlib,json,sys,zipfile,gzip,math,csv,statistics
import numpy as np
from collections import defaultdict
home=Path(__file__).resolve().parent
root=home.parents[1]
docs=root/'docs'/home.name
assets=root.parent/'sts2-assets/experiment-logs'/home.name
run=assets/'run01'
def read(path):
    op=gzip.open if path.suffix=='.gz'else open
    with op(path,'rb')as f:return json.load(f)
def digest(file):
    h=hashlib.sha256()
    with file.open('rb')as f:
        for block in iter(lambda:f.read(524288),b''):h.update(block)
    return h.hexdigest()
def rows(name):
    with (docs/(name+'.csv')).open(encoding='utf8',newline='')as f:return list(csv.DictReader(f))
def verify_intervals():
    for summary,raw,metric,tag in [('FIRST','ROOT_DIFF','du','stratum'),('ONLINE','COMBAT_DIFF','dhp','group')]:
        table=rows(raw)
        for row in rows(summary):
            if row[tag]!='all':continue
            d=defaultdict(list)
            for x in table:
                if x['method']==row['method']and x['ref']==row['ref']:d[x['donor']].append(float(x[metric]))
            assert len(d)==40
            values=np.asarray([statistics.mean(d[k])for k in sorted(d)])
            assert all(len(v)==(2 if metric=='du'else 1)for v in d.values())
            rng=np.random.default_rng(82490)
            reps=rng.choice(values,size=(8192,40),replace=True).mean(axis=1)
            scores=[statistics.mean(values),np.quantile(reps,.025),np.quantile(reps,.975)]
            assert all(abs(float(row[s])-v)<=1.1e-6 for s,v in zip(('avg','low','high'),scores))
            if row['method']=='target'and row['ref']=='rank0':print(summary,tuple(round(float(q),6)for q in scores))
    for x in rows('COST'):
        recs=[v for v in rows('COMBAT')if v['method']==x['method']]
        assert len(recs)==40 and sum(int(float(v['vsP'])>20)for v in recs)==int(x['exceed'])
        assert abs(statistics.mean(float(v['ms'])for v in recs)-float(x['ms']))<1.e-6
    print('paired intervals and live timing verified')
def archive(full):
    closed=read(run/'closed.json')
    for section,file in [('manifest',run/'inventory.gz'),('handoff',assets/'COMBAT-ROLLOUT-1-HANDOFF.zip')]:
        assert digest(file)==closed[section]['sha256'] and file.stat().st_size==closed[section]['size']
    assert digest(docs/'REVIEW.json')==closed['review']==digest(run/'review.json')
    assert digest(run/'freeze.json')==closed['freeze']and read(docs/'FREEZE.json')==read(run/'freeze.json')
    with zipfile.ZipFile(assets/'COMBAT-ROLLOUT-1-HANDOFF.zip')as z:
        prefix='COMBAT-ROLLOUT-1/'
        assert z.testzip()is None
        hashes=z.read(prefix+'SHA256SUMS').decode().splitlines()
        assert len(hashes)==closed['light']==len(z.namelist())-1
        for line in hashes:
            target,name=line.split('  ',1)
            assert root in (root/name).resolve().parents
            assert target==digest(root/name)==hashlib.sha256(z.read(prefix+name)).hexdigest()
    if full:
        index=read(run/'inventory.gz');assert len(index)==closed['items']
        for rel,stats in index.items():
            path=(assets/rel).resolve();assert assets in path.parents
            assert path.stat().st_size==stats['size'] and digest(path)==stats['sha256']
    print('archive OK',closed['items'],closed['handoff'])
if __name__=='__main__':
    verify_intervals()
    if '--archive'in sys.argv:archive('--full'in sys.argv)
