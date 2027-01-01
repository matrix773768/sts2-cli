"""Plan continuations. One distinct external key per root and condition."""
from mount121 import src
from lab121 import *
INDEX=read(old.H/'index.json')
def job(b,host,r,key,side):
    pre=r['prefix']+r['actions'][side]
    z=host.run(b,src.j.cfg('Plan'),dict(audit_force=pre,resalt_at=len(r['prefix']),resalt_key=key))
    v=z['world'];s=v['settled'][0]
    assert v['tape'][:len(pre)]==pre and(not v['search_log']or v['search_log'][0]['step']==len(pre))
    return dict(side=side,key=key,hp=s['hp'],win=s['win'],tape=v['tape'],seconds=z['wall'])
def tickets(label,part='0',stride='1'):
    guard()
    roster=read(W/f'rosters/{label}.gz')
    rows=[]
    for i,r in enumerate(roster):
        if i%int(stride)!=int(part)or not r['plan']:continue
        p=W/f"tickets/{label}/{r['root']}.gz"
        if p.exists():continue
        assert INDEX[r['id']]['split']==r['split']
        rows.append((r,p,src.entry(INDEX[r['id']])))
    if not rows:return
    t=time.monotonic();cost=Counter()
    with closing(src.n.start())as host:
        for i,(r,p,b) in enumerate(rows):
            guard(False)
            batch=[]
            for key in r['seeds']:
                for side in range(len(r['actions']))[::1-2*(key%2)]:
                    v=job(b,host,r,key,side)
                    batch.append(v)
                    cost.update(tickets=1,seconds=v['seconds'])
            save(p,dict(r=r,rows=batch))
            if i%3==0:print(label,part,i,cost,time.monotonic()-t,flush=True)
        assert not host.identity()['denied']
    save(W/f'cost/{label}_{part}_{time.time_ns()}.json',dict(totals=cost,wall=time.monotonic()-t))
def pilot():
    v=read(F/'pairs/train.json')
    a=[dict(r,plan=True,split='train',seeds=[1302000000000000+i])for i,r in enumerate(v[:3])]
    save(W/'rosters/pilot.gz',a)
    tickets('pilot')
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
