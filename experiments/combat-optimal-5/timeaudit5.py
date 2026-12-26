"""Reconcile both inverse readers on every compared child and check
the saved witness material. No result is supplied to any playing policy."""
from timeverify5 import *
def publish_all():
    d=J/'delayed'
    b,c=[d/k/'tiers1'for k in ['dtB','dtC']]
    meta=[read(p.with_suffix('.json'))for p in [d/'dtB/tiers0',b,c]]
    assert len({(m['n'],m['value'],m['start'])for m in meta})==1
    total=0;actions=0;count=0
    for p in b.glob('*.gz'):
        r=read(p);q=read(c/p.name)
        assert all(q[k]==r[k]for k in ('s','t','detail','offered','value','action','children'))
        assert p.stem==identity(q['t'],tuple(map(int,q['s'])))
        count+=1;total+=len(q['offered']);actions+=len(q['detail'])
    assert count==meta[2]['n']==len(list(c.glob('*.gz')))
    rows=[]
    for k in (18642,30178):
        root=d/f'verifyA/{k}'
        w=read(root/'witness.gz');q=w['summary']
        for name,item in w['policies'].items():assert hashfile(root/(name+'.txt'))==item['hash']
        assert q['suffix']==len(w['policies']) and q['offer']==len(w['menus'])
        assert F(q['value'])<=min(F(q['drink']),F(q['discard']))
        q.update(cost=float(F(q['value'])),immediate=float(F(q['drink'])),pass_cost=float(F(q['discard'])),additional_reader=int(k==30178),
                 tertiary_prefix=count if k==30178 else '',tertiary_choices=actions if k==30178 else '',tertiary_values=total if k==30178 else '')
        rows.append(q)
        print(q,now(),flush=True)
    sheet('TIMING',rows)
    publish('TIMING-READERS.json',meta)
if __name__=='__main__':publish_all()
