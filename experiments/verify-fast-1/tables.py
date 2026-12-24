"""Post-hoc clocks, bracketed analogs and independent per-block decomposition."""
from common import *
import math,csv,io,statistics
MODES=['FROZEN','FULL','TRAIN','DEV','ONLINE']
def save(name,rows):
    out=io.StringIO(newline='')
    wr=csv.DictWriter(out,fieldnames=list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n')
    wr.writeheader()
    wr.writerows({k:(round(v,6) if type(v)==float else v) for k,v in row.items()} for row in rows)
    put(D/name,'\ufeff'+out.getvalue())
def aggregate(paths):
    w=Counter();main=Counter();audit=Counter()
    spends=[];rates=[];q=0
    for d in paths:
        data=read(d/'block.json')
        t=read(d/'elapsed.json')
        main.update(data['main']['cost']);audit.update(data['audit']['cost'])
        rates.append(t['rate'])
        w.update(wall_s=t['wall'],cpu_s=t['cpu'],counts=data['main']['n'],units=data['main']['units'],
                 publish_s=t['publish'],first_s=data['first'],net=t['net'],quotes=data['main']['quotes'],
                 audit_quotes=data['audit']['quotes'],audit_units=data['audit']['units'],audit_s=data['audit']['cost'].get('worker',0),
                 audit_n=data['audit']['n'],risk=len(data['coverage']['risk']),extra=len(data['coverage']['extra']),
                 uniform=len(data['coverage']['uniform']),audit_bytes=data['audit']['size'])
        for y in data['rows']:spends.append(y['cost']['worker'])
    n=w['units']
    w.update(dict(play_s=main['play'],work_s=main['worker']))
    w['p95_ancestor_s']=sorted(spends)[math.ceil(.95*len(spends))-1]
    w['rate']=n/w['wall_s']
    w['cpu_ms']=1000*w['cpu_s']/n
    w['main_ms']=1000*(main['worker']-main['play'])/n
    w['finish_ms']=w['main_ms']+1000*(w['audit_s']+w['publish_s'])/n
    w['net_B_per_unit']=w['net']/n
    w['play_ms']=w['play_s']*1000/n
    w['min_rate']=min(rates);w['max_rate']=max(rates)
    w['audit_fraction']=w['audit_n']/w['counts']
    w['verification_coverage']=(w['quotes'] if d.name in MODES[:2] else w['audit_quotes'])/w['quotes']
    if d.name in ('TRAIN','DEV'):w['uniform_miss_1']=1-2/64
    w['first_s']/=len(paths)
    w['cold_excluded']=True
    return dict(w),main,audit
def breakdown(c,n):
    direct=['play','source','settle_sec','act_sec','boundary_sec','outer_sec','retrace','quotes_sec','train_sec','archive','online','fingerprint','reader','record']
    values={k:c[k] for k in direct}
    values['service_other']=c['service']-sum(c[k] for k in direct if k.endswith('_sec') and k!='train_sec')-c['play']-c['retrace']
    values['host_other']=c['worker']-sum(values.values())
    assert abs(sum(values.values())-c['worker'])<.001
    for key in ['BC','D','old_wait','file_read','file_write']:
        values['nested_'+key]=c[key]
    for tail in ['.encode','.pipe','.decode','native_ns','prefix_ns','clone_ns','init_ns','condition_ns','body_ns']:
        values['nested_'+tail.lstrip('.')]=sum(v for k,v in c.items() if k.endswith(tail))*(1e-9 if tail.endswith('_ns') else 1.)
    f={k:v*1000/n for k,v in values.items()}
    f['worker']=c['worker']*1000/n
    return f
def physical(c):
    return {k:v for k,v in c.items() if k.endswith(('_jobs','.requests','.create','.hit','.clone','.prefix','.paired','.steps','.sampled','.build','.bytes','wire_in','wire_out'))}
def groups(name):
    f=T/name
    ds=sorted((x for x in f.glob('b[0-9]*') if (x/'match.json').is_file()),key=lambda x:int(x.name[1:]))
    return ds
def ratios(name,ds):
    stats={}
    for m in MODES:
        stats[m]=aggregate([d/m for d in ds])[0]
        x=stats[m];o=stats[MODES[0]]
        x.update(speed=x['rate']/o['rate'],reduce=1-x['finish_ms']/o['finish_ms'])
    return stats
def drift(name):
    ds=groups(name)
    fw=ratios(name,ds[::2]);rv=ratios(name,ds[1::2])
    r={}
    for k in MODES[1:]:
        a,b=fw[k]['speed'],rv[k]['speed']
        r[k]=dict(forward=a,reverse=b,trigger=(a-1)*(b-1)<0 or abs(math.log(a/b))>.20)
    return r
def run():
    allrows=[];summary=[];parts=[];counts=[];meters=[];cold=[]
    for name in ('checkF',):
        f=T/name
        ds=groups(name)
        assert len(ds)==4
        for d in ds:
            for k,v in ratios(name,[d]).items():
                allrows.append(dict(panel=name,block=d.name,reverse=bool(int(d.name[1:])%2),mode=k,**v))
        for m,v in ratios(name,ds).items():
            a,b,c=aggregate([d/m for d in ds])
            summary.append(dict(panel=name,mode=m,**v))
            parts.append(dict(panel=name,mode=m,**breakdown(b,a['units'])))
            counts.append(dict(panel=name,mode=m,**physical(b)))
        warm=read(f/'preheat.json')
        for p in (f/'warm').glob('*.json'):
            h=read(p);cold.append(dict(panel=name,pid=p.stem,init=h['cold'],worker=h['worker'],wall=warm['seconds'],
                 cpu=warm['cpu'],**{k:v[0] for k,v in h['rows'].items()}))
        pilot=T/'pilotF4'
        for role,items in read(pilot/'meter.gz')['totals'].items():
            meters.append(dict(panel=name,role=role,**items))
    save('BLOCKS.csv',allrows);save('SUMMARY.csv',summary);save('COST.csv',parts)
    save('PHYSICAL.csv',counts);save('COLD.csv',cold);save('METER.csv',meters)
    save('RISK.csv',[dict(n=64,sample=2,bad=x,miss=audit_sample.miss(64,2,x)) for x in [1,2,3,4,8,16,32]])
    for name in ('checkF',):
        print(name,drift(name))
if __name__=='__main__':run()
