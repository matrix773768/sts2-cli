"""Validate individual producer receipts before sealing the full trees."""
from resume import *
from archive import scan
from concurrent.futures import ThreadPoolExecutor
def verify_marker(p):
    meta=read(p)
    if p.suffix=='.ok':
        ext={'centre':'.npy','refresh':'.npy','opening':'.csv'}.get(p.parent.name,'.gz')
    else:
        ext='.csv'
        assert meta.get('rc',0)==0,p
    raw=p.with_suffix(ext)
    assert 'sha'in meta and digest(raw)==meta['sha'],p
    return (str(p.relative_to(W).parent).split(os.sep)[0],p.suffix,meta.get('peak')or 0,
            meta.get('ram')or 0,meta.get('free')or 0)
def verify():
    safe()
    files=[p for p,n in scan(W)if p.suffix in ('.ok','.run')]
    with ThreadPoolExecutor(3)as pool:
        marks=list(pool.map(verify_marker,files))
    builds={}
    for p in sorted((OUT/'build').glob('*/pin.json')):
        r=read(p);q=p.parent/'rep22_act2_1.exe';b=r['binary']
        assert q.stat().st_size==b['bytes']and digest(q)==b['sha256']and digest(p.parent/'input.json')==r['input']
        builds[p.parent.name]=b['sha256']
    stats=[]
    for folder in sorted(set(r[0]for r in marks)):
        members=[r for r in marks if r[0]==folder]
        stats.append(dict(folder=folder,ok=sum(x[1]=='.ok'for x in members),runs=sum(x[1]=='.run'for x in members),
            peak=max(x[2]for x in members),ram_min=min((x[3]for x in members if x[3]),default=''),
            free_min=min((x[4]for x in members if x[4]),default='')))
    assert max(x[2]for x in marks)<5500000000
    save(DOC/'RECEIPTS.csv',stats)
    print(collections.Counter(q[1]for q in marks),len(builds),max(x[2]for x in marks),
        min(x[3]for x in marks if x[3]),min(x[4]for x in marks if x[4]))
if __name__=='__main__':verify()
