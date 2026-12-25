"""All-fight equivalence check. Folded into escrow only after independent replay qualification."""
from nbase import *
from concurrent.futures import ProcessPoolExecutor
import functools
def clean(obj):
    if isinstance(obj,list):return [clean(x)for x in obj]
    if isinstance(obj,dict):
        return {k:clean(z)for k,z in obj.items() if k not in ['nplan','native_profile','elapsed3','price_sec','generation_ns','seconds',
            'cpu','ns','proposer','submission'] and not k.endswith(('_ns','_s','_us'))}
    return obj
def attest(x):
    w=x['world'];p=x['proof'];r=x['result'];assert x['verified'] and x['verification']=='FULL'
    return dict(world=sig([w[k]for k in ('world','tape','settled','ov_end','ov_fights','act2_milestones','hash','audit_root_public','cards')]),
       lanes=sig(clean([r['c_receipts'],r['b_receipts'],w['por']['additional']])),
       calls=sig([w['por']['cHead'],x['lanes']]),policy=sig(clean(w['search_log'])),
       strict=sig([p[k]for k in ('trace','settlement','boundary','counts')]))
def matched(task):
    m,rows=task
    opened={};result=[]
    def get(q):
        tag=q['origin_run']
        if tag not in opened:
            path=T/'fixed'/tag/'receipts'/m[:2]/(m+'.gz')
            assert fh(path)==q['file']
            opened[tag]={x['info']['key']:x['ticket']for x in read(path)['items']}
        return opened[tag][q['key']]
    for a,b in rows:
        assert a['entry']==b['entry'] and a['tape']==b['tape'] and a['trace']==b['trace']
        x=get(a);y=get(b)
        u=attest(x);v=attest(y);assert u==v,(m,a['rank'],[k for k in u if u[k]!=v[k]])
        result.append([a['rank'],m,a['cost'],b['cost'],a['cpu'],b['cpu'],a['steps'],a['crows'],a['decisions'],a['origin_run'],b['origin_run'],u])
    return result
def run(tag,a='W',b='N2816m7',workers=4):
    p=T/'fixed'/tag;v=read(p/'verified.json');assert v['results']==fh(p/'matrix.gz')
    table=defaultdict(dict);by=defaultdict(list)
    for y in read(p/'matrix.gz'):
        if y['arm']in(a,b):
            assert y['full']
            table[y['rank']][y['arm']]=y
    for k,x in table.items():
        m=x[a]['master'];assert m==x[b]['master'];by[m].append((x[a],x[b]))
    with ProcessPoolExecutor(int(workers))as ex:rows=[o for z in ex.map(matched,by.items())for o in z]
    assert len(rows)==v['entries']==len(table)
    h=put(p/f'parity-{a}-{b}.gz',dict(verified=fh(p/'verified.json'),rows=sorted(rows),reader=fh(Path(__file__))))
    timing=[q for q in rows if q[9]==q[10]]
    print(tag,len(rows),sum(z[8]for z in rows),sum(z[6]for z in rows),sum(z[7]for z in rows),len(timing),
          sum(k[3]for k in timing)/sum(k[2]for k in timing)if timing else None,h)
if __name__=='__main__':run(*sys.argv[1:])
