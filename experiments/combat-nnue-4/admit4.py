from design4 import *
from sources4 import blocked
def panels():
    t=base()
    cfg=design()
    allrows={r['rank']:r for r in get('pool.gz')['rows'] if r['rank'] in cfg['L']+cfg['R']}
    assert len(allrows)==272 and len({r['donor'] for r in allrows.values()})==272
    assert not {r['donor'] for r in allrows.values()}.intersection(get('pool.gz')['excluded'])
    view=t.access.load_dev()
    count=0
    for r,g,_ in t.verify_all(set(allrows)):
        t.access.require_dev(view,r['entry'],r['donor'])
        v=allrows[r['rank']]
        assert v['key']==t.key(r) and t.donor(r)==v['donor']
        assert list(g.code)==v['code'] and list(g.init)==v['state'] and g.x[121]==0 and not blocked(r)
        count+=1
    assert count==272 and len({sha(raw([v['code'],v['state']])) for v in allrows.values()})==272
    print('verified',count)
    save('cold/admission.json',dict(verified=count,access=pin(Path(t.access.__file__)),design=pin(OUT/'design.json')))
def prefixes():
    t=base()
    import orjson
    v=rows()
    sample=sorted(v,key=lambda r:number('prefix4',r['entry']))[:128]
    paths=history('closed.json')['inputs']
    probe=t.b.Probe('g3')
    logs=[]
    try:
        for r in sample:
            seed=r['seed']
            f=LOG/f'rep12j-hard-learn/first/sources/train/{seed-seed%8}.json.gz'
            assert pin(f)==paths[f.relative_to(ROOT.parent).as_posix()]
            w=orjson.loads(gzip.decompress(f.read_bytes()))['worlds'][seed%8]
            assert w['world']==seed and w['settled'][r['slot']]['entry_step']==r['offset']
            frame,=probe(seed=seed,prefix=w['tape'][:r['offset']],init=True)
            assert sha(t.raw(frame))==r['public']
            logs.append(r['public'])
    finally:probe.close()
    print('prefix',len(logs))
    save('cold/training.json',logs)

def features_all():
    source=rows()
    x=features();at=0
    for k in range(8):
        f=Z3/f'full/bank/{k}.f32'
        mem=np.memmap(f,mode='r',dtype='<f4').reshape(-1,373)
        assert np.array_equal(mem,x[at:at+len(mem)])
        with service(Z3/'reader','G1',f) as h:
            for b in stream('bank',k):
                i=b['index']
                assert source[i]['split']!=2
                z=send(h,'bank',source[i],b['salt'],b['role'],0,len(b['M']),*(u for m in b['M'] for u in [m[3],0]))
                assert [v[:7] for v in z['V']]==b['F']
                assert [v[1] for v in z['K']]==[m[1] for m in b['M']]
        at+=len(mem)
        print('features',k,at)
    assert at==len(x)
    save('review/features.json',dict(n=at,sha=digest(OUT/'features.f32'),reader=pin(Z3/'reader/full.exe')))
if __name__=='__main__':panels();prefixes();features_all()
