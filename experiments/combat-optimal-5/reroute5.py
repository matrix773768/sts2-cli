"""Second run on each exact failing prefix, unaffected by RNG consumption
when other trials are fixed. Continue deterministically only for diagnosis."""
from opt import *
def run(tag):
    if tag=='fy1':
        import jointlast5 as impl
        impl.activate();ver='ly2'
    else:
        assert tag=='coin1'
        import wealth5 as impl
        impl.setup();ver='coinB'
    a=impl.a;d=J/f'generated/sequence/{tag}'
    failures=[]
    for j in range(read(d/'test.json')['count']):
        f=d/f'trials/{j:05}.gz';z=read(f)
        if z.get('err'):failures.append((j,z))
    assert len(failures)==sum(read(d/'test.json')['issues'].values())
    p=impl.Probe('g3');m=impl.Machine(ver)
    out=[]
    for j,z in failures:
        picks=iter(z['picks']);labels=iter(z['path'])
        def choose(frames,m,arm):return next(picks),None
        def agent(g,s,m,v,j):
            word=next(labels,None)
            if word is None:return min(v),None
            [act]=[b for b in v if g.label(b)==word]
            return act,None
        root,log=a.turns0(p,m,z['inp'],z['order'],choose)
        assert log==z['opened']
        result=a.rollout(p,m,root,agent)
        assert [u['label']for u in result['states']][:len(z['path'])]==z['path']
        out.append(dict(j=j,trial=sha(raw(z)),run=result,prefix=z['path'],picks=z['picks']))
    p.close();m.close()
    print(tag,len(out),Counter('/'.join(sorted(r['picks']))for r in out).most_common(5),now(),flush=True)
    store(d/'repeat.gz',dict(at=now(),ver=ver,records=out))
if __name__=='__main__':run(sys.argv[1])
