"""Cold native training prefixes and independent PyTorch/Rust comparison.
NNUE-2 weights use an identical wire format. No access to its holdout labels."""
from series3 import *
def prefixes():
    t=base()
    import orjson
    v=rows('full')
    sample=sorted(v,key=lambda r:number('prefix3',r['entry']))[:128]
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
def parity():
    import model1 as m
    m.torch.set_num_threads(2)
    src=rows('full')
    samples=[]
    for k in range(8):
        off=0
        data=np.memmap(OUT/f'full/bank/{k}.f32',dtype='<f4',mode='r').reshape(-1,373)
        for rec in readlog(OUT/'full/bank',k):
            r=src[rec['index']]
            width=sum(rec['M'][v[0]][9] and not v[6] for v in rec['F'])
            if number('cal3',r['entry'])%160==0 and width:
                samples.append((r,rec,data[off:off+width,16:].copy()))
            off+=width
        assert off==len(data)
    results=[]
    for a in ['G1',*STUDENTS]:
        torchfile=model(a).with_name('C.pt')
        mo=m.restore(torchfile)
        prices=[]
        with service('reader',a) as h:
            for r,rec,_ in samples:
                args=[i for q in rec['M'] for i in [q[3],0]]
                z=send(h,'bank',r,rec['salt'],1,0,len(rec['M']),*args)
                prices.extend(row[7]/1000 for row in z['V'] if rec['M'][row[0]][9] and not row[6])
        x=np.concatenate([v for _,_,v in samples])
        with m.torch.no_grad():
            pred=mo(m.torch.tensor(x)).clamp_min(0).numpy()
        e=abs(pred-prices)
        assert len(e)==len(prices) and e.max()<.002
        print(a,len(prices),round(e.max(),7),flush=True)
        results.append(dict(model=a,entries=len(samples),predictions=len(prices),maximum=float(e.max()),
                  sha=verify_weight(a),checkpoint=pin(torchfile)))
    table('PARITY.csv',results)
if __name__=='__main__':
    for mode in sys.argv[1:]:
        if mode=='prefix':prefixes()
        else:parity()
