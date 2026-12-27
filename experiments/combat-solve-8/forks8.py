"""Evaluate every candidate of the four first-rung wide openings. Vary the
original prefix only. A completed contender is a new upper witness, never a
lower bound. Keep survivors and omissions, then replay in a second process."""
from inter8 import *
from policy8 import evaluate as price8
from policyread8 import review as replay8
from fractions import Fraction as Q
from collections import Counter
def file(j,n):return Z/f'policytrial/forks39/{j}-{n}.gz'
def cases():
    preflight()
    root=read(Z/'stops/primary.gz')
    counts=0
    for v in root['rows']:
        j=v['j']
        p=Z/f'proof/primary1/{j}.gz'
        if not p.is_file():continue
        x=read(p)
        if x['status']!='wide':continue
        assert x['key']==v['key'] and Q(x['width'])>2
        counts+=1
        yield root['tag'],root['arm'],v,x
    assert counts==4
def run(mode,seconds):
    assert mode in ('run','read')
    start=NS();check=mode=='read';out=[];stats=Counter()
    hard=start+int(seconds)*10**9
    for tag,arm,v,x in cases():
        j=v['j'];g,s=subject(v)
        with worker8(tag)as u:
            q,_=quote(g,s,u,arm,0)
            frozen=read(Z/f'paired/transfer/{j}.gz')['results'][arm]['quotes'][0]
            for item in [q,frozen]:del item['ns']
            assert raw(q)==raw(frozen) and v['path']==q['path']
            paths=set()
            for n,choice in enumerate(q['choices']):
                path=choice['path'];p=file(j,n);pivot=dict(v,path=path)
                live=(n==q['best']);assert path
                paths.add(tuple(path))
                stub=dict(j=j,rank=v['rank'],arm=arm,tag=tag,key=v['key'],n=n,path=path)
                if not check:
                    if p.exists():continue
                    if NS()>hard:print('paused',j,n,stats,flush=True);return
                    z=price8(u,pivot,arm,2400,2.,override=path)
                    if live and z['status']!='complete':
                        # Preserve any local timeout. Reuse only the exact same
                        # old winner that independently generated the case.
                        stub['incomplete_live']=z
                        z=read(Z/f'policytrial/primary1/{j}.gz')
                        assert z['key']==v['key'] and z['status']=='complete'
                    save(p,dict(z,**stub));stats[z['status']]+=1
                else:
                    z=read(p) if p.is_file()else dict(stub,status='unmeasured')
                    assert all(z[k]==w for k,w in stub.items())
                    row=dict(j=j,rank=v['rank'],i=n,live=int(live),prefix=' '.join(map(str,path)),paid=choice['cost'],
                             samples=choice['n'],fail=choice['failed'],mean=str(Q(choice['total'],choice['n']))if choice['n']else'',
                             status=z['status'],calls=z.get('calls',0),seconds=z.get('elapsed',0),review_ns='',price='',worst='',turns='',
                             live_cost=x['price'],lower=x['lower'],gain='',price_minus_mean='',receipt=hashfile(p)if p.is_file()else'')
                    if z['status']=='complete':
                        tick=NS();a=replay8(u,z,pivot,override=path)
                        base=Q(x['price']);assert Q(x['lower'])<=a
                        if live:assert a==base
                        row.update(review_ns=NS()-tick,price=str(a),worst=z['worst'],turns=z['horizon'],gain=str(base-a),
                                   price_minus_mean=str(a-Q(row['mean']))if row['mean']else'')
                    out.append(row);stats[z['status']]+=1
            print(mode,j,v['rank'],len(paths),q['roots'],stats,round((NS()-start)*1e-9,2),timestamp(),flush=True)
    if check:
        for j in sorted({r['j']for r in out}):
            rows=[x for x in out if x['j']==j and x['price']]
            if rows:
                top=min(rows,key=lambda r:Q(r['price']))
                print(j,top['i'],top['prefix'],float(Q(top['price'])),float(Q(top['gain'])),top['samples'],top['mean'])
        csv8(D/'FORKS.csv',out)
if __name__=='__main__':run(*sys.argv[1:])
