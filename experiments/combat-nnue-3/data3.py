"""Materialize a fixed public proposal bank once. Label each arm on the
same observed steps. No teacher input is accepted in the bank's sampler."""
from sources3 import *
from bridge3 import *
from concurrent.futures import ThreadPoolExecutor
import numpy as np
BUILD='v1'
def design():
    v=get('design.json')
    assert v['pool']==pin(OUT/'pool.gz') and v['binary']==pin(executable(BUILD))
    assert v['source']==pin(PREV/'real/source.gz') and v['G1']==verify_weight('G1')
    return v
def config(name):
    if name=='scout':return dict(tickets=6,workers=8,phases=6,limit=360)
    return design()
def rows(name):
    a=[r for r in training() if r['split']!=2]
    return a[:config(name)['limit']]
def recipe(name,op):
    return {'bank':('G1',0),'F2':('G1',0),'G2':('G1',1),'F3':('G1',1),
            **{'G3'+s:('G2'+s,1) for s in 'abc'}}[op]
def readlog(d,i):
    with gzip.open(d/f'{i}.gz','rt') as f:
        for line in f:yield json.loads(line)
def records(name,op):
    d=OUT/name/op
    for i in range(config(name)['workers']):yield from readlog(d,i)
def checkbank(name):
    d=OUT/name/'bank'
    v=get(d/'receipt.json')
    for f,h in v['files'].items():assert digest(d/f)==h
    return pin(d/'receipt.json')
def run(name,op):
    guard()
    cfg=config(name)
    build=BUILD
    workers=cfg['workers']
    a=rows(name)
    weight,teacher=recipe(name,op)
    bank=op=='bank'
    d=OUT/name/op
    ref=OUT/name/'bank'
    n=cfg['tickets']
    assert bank or name=='scout' or checkbank(name)
    d.mkdir(parents=True)
    stamp3=dict(weight=weight,teacher='visitor' if bank else (weight if teacher else 'cheap10'),fingerprint=verify_weight(weight),width=12,
            budget=n,exe=pin(executable(build)),source=pin(PREV/'real/source.gz'),records=len(a),phases=cfg['phases'],
            bank=None if bank else pin(ref/'receipt.json'),stream='iter3-'+op[1] if not bank else 'visit3',
            contract='floor 0 gross, infinite HP. No paid fragment in suffix. Separate shift per menu. 96 suffix limit.')
    save(d/'spec.json',stamp3)
    def worker(k):
        counts=Counter()
        parents=iter(()) if bank else readlog(ref,k)
        with service(build,weight,d/f'{k}.f32' if bank else None) as h,gzip.open(d/f'{k}.gz','xb',compresslevel=2) as log:
            for index in range(k,len(a),workers):
                if index%(workers*80)<workers:guard()
                r=a[index]
                salt=number('visit3',name,r['entry'])
                if bank:
                    # 40/40/20 percent by entry, using a disjoint deterministic hash.
                    role=[0,1,0,1,2][number('access3',r['entry'])%5]
                    obj=send(h,'collect',r,salt,role,cfg['phases'],0)
                    counts['role'+str(role)]+=1
                else:
                    b=next(parents)
                    assert b['index']==index and b['salt']==salt
                    role=b['role']
                    args=[x for row in b['M'] for x in (row[3],number('iter3',name,op[1],r['entry'],row[0]))]
                    obj=send(h,'label',r,salt,teacher,len(b['M']),n,*args)
                    assert [m[:-1] for m in obj['M']]==[m[:-1] for m in b['M']]
                    assert [m[:7] for m in obj['F']]==b['F'] and obj['E'][0][:2]==b['E'][0][:2]
                    assert [m[-1] for m in obj['M']]==args[1::2]
                    counts['over64']+=obj['E'][0][2]
                counts['visits']+=len(obj['M'])
                counts['choice']+=sum(m[9] for m in obj['M'])
                counts['terminal']+=sum(f[6] for f in obj['F'])
                counts['candidates']+=len(obj['F'])
                for f in obj['F']:
                    phase,j,word,length,paid,state,won,*tickets=f
                    needs=obj['M'][phase][9] and not won
                    assert len(tickets)==(n if needs and not bank else 0)
                    counts['label_rows']+=int(needs)
                    counts['trials']+=len(tickets)
                    counts['cuts']+=tickets.count(-1)
                    counts['mask']+=int(-1 in tickets)
                log.write(raw(dict(index=index,role=role,salt=salt,**obj))+b'\n')
                if index%2000==0:print(name,op,index,len(a),flush=True)
            assert next(parents,None) is None
        return counts
    start=stamp()
    with ThreadPoolExecutor(workers) as pool:
        allc=sum(pool.map(worker,range(workers)),Counter())
    tm=duration(start,stamp())
    files={f.name:digest(f) for f in sorted(d.glob('*'))}
    size=sum((d/f).stat().st_size for f in files)
    obj=dict(clock=tm,counts=allc,files=files,storage=size,per1000={i:round(tm[i]/1e6/allc['choice'],4) for i in ('cpu','wall')})
    save(d/'receipt.json',obj)
    print(name,op,allc,obj['per1000'],size,flush=True)
if __name__=='__main__':
    for op in sys.argv[2:]:run(sys.argv[1],op)
