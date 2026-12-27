"""Write once checkpoint. Summarize monitor samples from this run only."""
from ctx8 import *
def peaks():
    rows=[];bad=[];jobs=0
    for p in sorted((Z/'monitor').glob('*.jsonl')):
        jobs+=1
        with p.open('rb')as f:
            for t in f:
                a=orjson.loads(t)
                if a.get('breach')or a.get('decision','GO')!='GO':bad.append(p.name)
                for r in a.get('minutes',{}).values():rows.append(r)
    return dict(files=jobs,alerts=bad,disk=min(min(r['free'].values())for r in rows),memory=min(r['ram']for r in rows),
              job=max(r['peak']for r in rows),private=max(r['private']for r in rows),commit=max(r['commit']for r in rows))
def checkpoint(tag,census,phase,estimate,message):
    busy=gate()
    summary=peaks()
    meta=read(Z/f'build/{tag}/meta.json')
    costs=0
    for p in Z.rglob('*'):
        if p.is_file():costs+=p.stat().st_size
    pins=['donors.gz','parent.json',f'build/{tag}/meta.json',f'build/{tag}/code.zip',f'scan/{census}.gz']
    if (Z/'freeze.json').is_file():pins.append('freeze.json')
    status=dict(at=timestamp(),phase=phase,version=tag,binary=meta['binary'],clock=watch.start,elapsed=elapsed(),left=36000-elapsed(),
               net=watch.bill['net'],storage=watch.bill['seal'],baseline=BASE,head=HEAD,next=message,expected_s=int(estimate),
               resources=busy,peaks=summary,logical_bytes=costs,pins={k:hashfile(Z/k)for k in pins})
    save(f'control/{time.time_ns()}.json',status)
    print(status['at'],summary,costs)
if __name__=='__main__':checkpoint(*sys.argv[1:])
