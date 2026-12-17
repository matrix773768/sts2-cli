"""One-way close of this read-only analysis. No seal can reopen itself."""
from base13 import *
from datetime import datetime
from meter13 import alloc
def seal():
    assert __debug__ and not (WORK/'closed.json').exists()
    start=read(WORK/'start.json')
    assert start['base']==BASE and sha(REPO/'configs/rep-battle-official.json')==POL
    for n in (10,11,12):manifest(n)
    assert all(not list(base.rglob('*.stage')) for base in (WORK,ROOT))
    assert all(f.is_file() for f in OUT.iterdir())
    runs=sorted((read(f) for f in (WORK/'runs').glob('*.json')),key=lambda r:r['started'])
    assert all(v['active_after']==0 for v in runs)
    done={r['label'] for r in runs if not r['exit']}
    required={'reference','deepBefore','deepAfter','infer2','abs','rank','profile','tests3','compatible2','integrity',
              'read12','read10','read11','pools','join','trees2','roots','figure1','figure2','review'}
    required.update(['margins','equivalence','matched','retest','coverage','regression'])
    assert required<=done,required-done
    out=[]
    for row in runs:
        a={k:v for k,v in row.items() if k not in ('args','pid')}
        a['reported_cpu']=row['cpu']
        if row['label']=='infer2':a['reported_cpu']+=read(WORK/'forward.json')['process_cpu']
        if row['label']=='pools':a['reported_cpu']+=read(WORK/'pool_cost.json')['cpu']
        out.append(a)
    table('jobs.csv',out)
    emit('sources.json',{p.name:sha(p) for p in ROOT.glob('*.py')})
    receipt=[r for n in (12,11,10) for r in read(OUT/f'receipts{n}.json')['rows']]
    total=sum(r['games'] for r in receipt)
    assert total==36864+224+32768+24*2048+36*2048
    free=shutil.disk_usage(ROOT).free
    spent=time.time()-datetime.fromisoformat(start['start']).timestamp()
    assert spent<5400 and alloc()<1_900_000_000
    cost=dict(start=start['start'],initial_free=start['first'],min_free=min(free,min(r['lowest'] for r in out)),free=free,
        wall_before_close=spent,cpu_hours_min=sum(r['reported_cpu'] for r in out)/3600,attempts=len(out),
        failed_attempts=[r['label'] for r in out if r['exit']],new_fights=0,training=0,closed_sources=OLD,
        records=total,inner_B=sum(r['B'] for r in receipt),inner_C=sum(r['C'] for r in receipt),
        approx_allocated=max(alloc(),max(r['max_alloc'] for r in out)),cpu_missing=['deepBefore child','unmetered inspections, writing and closure'])
    assert cost['min_free']>110_000_000_000
    emit('cost.json',cost)
    emit('manifest.json',{p.name:sha(p) for p in OUT.iterdir() if p.name!='manifest.json'})
    emit('inventory.json',{p.relative_to(WORK).as_posix():sha(p) for p in WORK.rglob('*') if p.is_file() and p.name not in ('closed.json','inventory.json')},WORK)
    closed=dict(base=BASE,policy=POL,start=start['start'],end=datetime.now().astimezone().isoformat(),
           manifest=sha(OUT/'manifest.json'),inventory=sha(WORK/'inventory.json'),reference=sha(ROOT/'reference/checksums.json'),
           active_after=0,automatic_promotion=False,free=shutil.disk_usage(ROOT).free)
    emit('closed.json',closed,WORK)
    print(cost,closed,sha(WORK/'closed.json'))
if __name__=='__main__':seal()
