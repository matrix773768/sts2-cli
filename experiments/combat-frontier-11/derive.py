"""Natural and counterfactual records. No future data enters model projection."""
from source11 import *
def recover(group,mode):
    t=time.monotonic();tot=Counter()
    index={r['id']:r for r in records(group)}
    if mode=='N':
        files=[OLDW/f"collect/{k}.gz" for k in index if (OLDW/f"collect/{k}.gz").exists()]
    elif mode=='G':files=sorted((W/('fresh'+group)).glob('*.gz'))
    else:files=sorted((W/mode).glob('*.gz'))
    with closing(Probe())as lab:
        for i,p in enumerate(files):
            dst=W/'native'/mode/group/p.name
            if dst.exists():continue
            x=read(p)
            if mode=='N':
                assert x['r']==index[x['r']['id']]
                x=dict(id=x['r']['id'],rows=[dict(a=0,u=0,key=None,tape=x['tape'],hp=x['outcome'])],step=None,root=p.stem)
            r=index[x['id']];b=entry(r)
            for row in x['rows']:
                y=lab(b,row['tape'],x['step'],row['key'])
                assert y['end']==row['hp'],(p,y['end'],row['hp'])
                y['cuts']=[c for c in y['cuts']if c['i']>=(x['step']or 0)]
                row.update(y);tot.update(traj=1,c=len(y['cuts']),nodes=sum(z['n'][0] for z in y['cuts']))
            x['donor']=r['donor']
            store(dst,x)
            if i%32==0:guard(False);print(group,mode,i,tot,flush=True)
    log(H/f"derive{mode}{group}{time.time_ns()}.json",dict(total=tot,seconds=time.monotonic()-t))
def pilot():
    r,b=next((r,entry(r)) for r in records('dev')if r['cell']=='1Elite')
    x=read(W/'trace/plan.gz')
    assert r==x['r']
    tape=x['x']['world']['tape']
    with closing(Probe())as pr:
        z=pr(b,tape)
        print(len(tape),z['end'],len(z['cuts']))
        for a in z['cuts'][:2]:
            print(a['c']['phase'],a['d']['board']['phase'],a['d']['menu'][:4],a['n'],a['paths'][:2],a['c']['enemies'][:1])
        print(z['trail'][:7])
        store(W/'trace/labels.gz',z)
if __name__=='__main__':
    if len(sys.argv)==1:pilot()
    else:recover(*sys.argv[1:])
