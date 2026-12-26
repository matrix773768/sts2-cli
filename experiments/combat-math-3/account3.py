"""Light read of minute extrema and all extra pair fields."""
from ctx3 import *
import datetime as dt
def report():
    stats=read(D3/'MAIN.json')
    rows=list(math3.read(D3/'PAIRS.csv'));assert len(rows)==48
    for k,v in stats['exploratory_only'].items():
        a,b=k.split('_')[:2];p=[r for r in rows if r['deck']==a and r['arm']==b]
        assert v['self_damage']==[sum(int(r[x])for r in p)for x in ['base_self','X_self']]
        assert v['same']==sum(int(r['physical_equal'])for r in p)
        assert v['worst']==min(p,key=lambda r:int(r['saving']))['master']
        assert v['max_extra']==max(0,-min(int(r['saving'])for r in p))
    group=Counter();logs=[];slots=[]
    for p in sorted((Z3/'monitor').glob('*.jsonl')):
        m,*events=map(json.loads,p.read_text().splitlines())
        assert events[-1]['phase']=='end'and all(e['decision']=='GO'and not e['breach']for e in events)
        sec=events[-1]['snapshot']['at']-events[0]['snapshot']['at'];job=m['args'][0];group[job]+=sec
        slots+=list(events[-1]['minutes'].values())
        logs.append(dict(name=p.name,job=job,s=sec))
    t0=dt.datetime.fromisoformat(read(Z3/'open.json')['start']).timestamp()
    z=dict(at=now(),elapsed=time.time()-t0,sums=dict(group),gates=len(logs),low_free=min(v['free']['C:']for v in slots),
        low_ram=min(v['ram']for v in slots),high_commit=max(v['commit']for v in slots),job_peak=max(v['peak']for v in slots),
        test_review=sum(group[k]for k in ('valid3','edge3','pilot3','freeze3','check3','reader3','results3','review3','diagnosis3')),
        bytes_preseal=sum(p.stat().st_size for p in Z3.rglob('*')if p.is_file()),pair_review=len(rows))
    print(z);put3(D3/'COST.json',dict(z,logs=logs))
if __name__=='__main__':report()
