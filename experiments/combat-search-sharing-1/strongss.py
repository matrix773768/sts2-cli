"""Common continuation on independent public conditional worlds.
No seed or hidden draw is supplied to the policy. Slots are fixed before play.
"""
from fixedss import sample,query
from panelss import *
from effects import ledger,menu,u
import statistics
def register(group,compare,version,domain):
    assert group in ('explore','tune','held')
    terms=[(q.split('@')[0],*map(int,q.split('@')[1:]))for q in compare.split(',')]
    v=[]
    for r in sample(group):
        items={};actions=None
        for name,m,s in terms:
            f=OUT/'fixed'/name/(r['key']+'.gz')
            x=read(f);a=ledger(x)[m][s]
            assert r==x['r']and s in (1,2)
            if actions is None:actions=menu(x)
            assert actions==menu(x)
            items[name+'@'+str(m)+'@'+str(s)]=[a,digest(f)]
        ids=list(dict.fromkeys(t[0]for t in items.values()))
        if len(ids)==1:continue
        v.append(dict(r=r,ids=ids,menu=actions,items=items))
    register_rows(v,version,domain,compare,group)
def register_rows(rows,version,domain,compare,group):
    assert 0<=int(domain)<4096
    assert len(rows)<65536
    rows.sort(key=lambda v:sha(raw(['independent',v['r']['key']])))
    for i,j in enumerate(rows):
        j['base']=(0xdf<<56)+(int(domain)<<44)+(i<<28)
    info(len(rows),len({t['r']['donor']for t in rows}),sum(len(e['ids'])for e in rows),
      save(f'cont/{version}/plan.json',dict(at=now(),rows=rows,compare=compare,domain=int(domain),group=group)))
def test(tag,version,n=3):
    tasks=get(f'cont/{version}/plan.json')['rows']
    with conf(),closing(Client(tag))as host:
        for e in tasks[:int(n)]:
            r=e['r'];args=dict(cont_ss=e['ids'],serial_ss=e['base']+(60000<<12),step_d=r['idx'])
            q=query(r)
            for cheap,count in [(True,32),(False,1)]:
                x=host.wide(q,**args,roll_ss=cheap,n_ss=count,diff_ss=True)
                assert x.get('menu')==e['menu'],str(x)[:400]
                y=host.wide(q,**args,roll_ss=cheap,n_ss=count,diff_ss=True,audit_salt=664841)
                assert x['menu']==y['menu']
                def actual(x):
                    return [[v[:7]+v[8:] for v in col] for col in x['runs']]
                assert actual(x)==actual(y)
                save(f'cont/{version}/test/{r["key"]}-{int(cheap)}.gz',orjson.dumps(dict(x=x,y=y)))
                info(r['key'],e['ids'],cheap,x['checks'],[v[:4]for v in x['runs'][0]],round(sum(v[7]for row in x['runs']for v in row)*1.e-9,2))
def work(tag,version,limit,first,n,block,roll,lane,total):
    check()
    stage=OUT/'cont'/version
    design=read(stage/'plan.json')
    rows=design['rows']
    lane,total,first,n,block,roll=map(int,(lane,total,first,n,block,roll))
    if int(limit):rows=rows[:int(limit)]
    assert first>=0 and first+n<=50000 and 0<block<=128
    batches=0;elapsed=0;jobs=0
    with conf(),closing(Client(tag))as host:
        for t in range(first,first+n,block):
            c=min(first+n-t,block)
            for i,e in enumerate(rows):
                if i%total!=lane:continue
                r=e['r']
                path=stage/('cheap'if roll else 'full')/f"{r['key']}-{t:05}.gz"
                if path.is_file():
                    assert read(path)['n']==c
                    continue
                guard()
                v=host.wide(query(r),cont_ss=e['ids'],serial_ss=e['base']+(t<<12),step_d=r['idx'],roll_ss=bool(roll),n_ss=c)
                if v.get('menu')!=e['menu']:
                    write(stage/f'error-{time.time_ns()}.json',dict(r=r,x=v))
                    raise AssertionError((r['key'],str(v)[:480]))
                assert len(v['runs'])==c and v['ids']==e['ids']
                for row in v['runs']:
                    for x in row:elapsed+=x[7]*1.e-9;jobs+=1
                write(path,orjson.dumps(dict(key=r['key'],tag=tag,n=c,offset=t,record=v)))
                batches+=1
                if batches in (1,4)or batches%25==0:info(version,lane,r['key'],batches,jobs,round(elapsed,1),round(elapsed/jobs,3))
        info(version,'done',lane,jobs,round(elapsed,1))
def results(version,n,roll=0,partial=False):
    stage=OUT/'cont'/version
    design=read(stage/'plan.json')
    mode='cheap'if int(roll) else 'full'
    rows=[]
    for i,e in enumerate(design['rows']):
        r=e['r'];key=r['key']
        paths=sorted((stage/mode).glob(key+'-*.gz'))
        vals=[];c=0.
        for path in paths:
            x=read(path);s=x['record']
            assert x['offset']==len(vals) and x['key']==key and s['ids']==e['ids'] and s['menu']==e['menu']
            assert s['start']==e['base']+(x['offset']<<12)and s['roll']==bool(int(roll))
            for row in s['runs']:
                assert len(row)==len(e['ids'])
                vals.append([b[0]for b in row])
                c+=sum(b[7]for b in row)/1e9
        if partial and len(vals)<int(n):continue
        assert len(vals)==int(n),(key,len(vals),n)
        gap=sum(None in v for v in vals)
        rows.append(dict(key=key,donor=r['donor'],cell=r['cell'],n=len(vals),bad=gap,seconds=c,details=e,raw=vals))
    return rows
if __name__=='__main__':
    cmd,*a=sys.argv[1:]
    if cmd=='run':lanes(int(a[-1]),'part',*a[:-1])
    elif cmd=='part':work(*a)
    elif cmd=='test':test(*a)
    elif cmd=='plan':register(*a)
    else:raise ValueError(cmd)
