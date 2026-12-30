"""Matched discovery controls, all rooted at the first displayed decision."""
from devresource import *
VARIANTS={
 'link':DEFAULT,
 'next':dict(DEFAULT,style='next'),
 'random':dict(DEFAULT,style='random'),
 'single':dict(DEFAULT,style='single'),
 'once':dict(DEFAULT,uses=1),
 'wide':dict(DEFAULT,flex=True,varied=True),
 'adjacent':dict(DEFAULT,style='next',delay=0),
 'quick':dict(DEFAULT,triple=False,short=2),
}
BAL=dict(DEFAULT,weighted=True,joint=True,short=4,replay=4)
REVISED={
 'cost':BAL,
 'broad':dict(BAL,varied=True,flex=True),
 'all':dict(BAL,short=12,replay=10),
 'plain':dict(DEFAULT,short=12,replay=10,joint=True),
 'reprice':dict(BAL,votes=16,protect=True),
}
def regrows():
    return [r for r in development()if r['cell']not in ('1Normal','1Weak')]
def compact(y):
    r=y['result']
    return dict(ns=y['ns'],head=front(y),tail=sha(orjson.dumps(r['tape'])),hp=r['settled'])
def lock(tag):
    rows=regrows();items=[]
    for r in rows:
        file=f"mechanism/{tag}/{r['id']}.gz"
        x=get(file);assert x['r']==r
        receipts=x['head'].get('resource',{}).get('rows',[])
        assert not receipts or len(receipts)==len(VARIANTS)
        packages=[(q.get('discovery')or{}).get('package')for q in receipts]
        items.append(dict(r=r,packets=packages,choices=[v.get('state')for v in receipts],digest=digest(OUT/file)))
    h=save(f"prestudy-{tag}.json",dict(at=now(),rows=items,config=VARIANTS,exe=compileplan.binary(tag)))
    info(h,len(rows),Counter(c for x in items for c in x['choices']))
def exercise(mode,tag,lane,total):
    if mode=='study':
        f=get(f"prestudy-{tag}.json")
        assert f['config']==VARIANTS and f['exe']==compileplan.binary(tag)
    with closing(Connection(tag))as h:
        for i,r in enumerate(regrows()):
            if i%int(total)!=int(lane):continue
            p=f"{mode}/{tag}/{r['id']}.gz";guard()
            if (OUT/p).exists():continue
            if mode=='mechanism':
                spec=dict(mode='panel',variants=list(VARIANTS.values()))
            else:
                x=f['rows'][i];file=f"mechanism/{tag}/{r['id']}.gz"
                assert x['r']==r and x['digest']==digest(OUT/file)
                spec=dict(mode='study',variants=x['packets'])
            y=h.run(r,dict(rule=spec,ticket=ticket(r,0,'unused-P'if mode=='mechanism'else'unused-Q')))
            z=compact(y);front0=z['head']
            blank={k:v for k,v in front0.items()if k!='resource'}
            if mode=='study':
                assert blank=={k:v for k,v in get(file)['head'].items()if k!='resource'}
            else:
                smoke=f"pilot/r1/{r['id']}.gz"
                if tag=='r2' and (OUT/smoke).exists():
                    w=get(smoke)['runs']['link']
                    assert blank=={k:v for k,v in front(w).items()if k!='resource'}
                    assert {k:v for k,v in note(y)['rows'][0].items()if k!='ns'}==note(w)
            save(p,orjson.dumps(dict(r=r,**z)))
            info(mode,r['id'],[k.get('state',len(k.get('grid',[])))for k in note(y).get('rows',[])],round(y['ns']/1e6))
if __name__=='__main__':
    op,*args=sys.argv[1:]
    if 'r3'in args:VARIANTS=REVISED
    if op=='lane':exercise(*args)
    elif op=='lock':lock(*args)
    else:lanes(3,'lane',op,*args)
