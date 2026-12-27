"""Cold source, menu, conditional-label and CPU-network verification."""
from bridge2 import *
import numpy as np
def attestation():
    import model1 as m
    m.torch.set_num_threads(2)
    spec=get('plan.json')
    s=get('schedule.json')
    root=OUT/'real'
    d=get(root/'source.gz')
    origin=d['rows']
    tags=[tag for tag,_,_ in s['ranges']]
    assert tags==d['files']
    masters={}
    ids=set()
    for tag,start,count in s['ranges']:
        z=get('sources/'+tag+'.gz')
        assert z['start']==start and len(z['files'])==count
        for f in z['files']:assert pin(ASSET/f['path'])==f['sha256']
        for r in z['rows']:ids.add(r['entry'])
    assert ids-set(get(root/'quarantine.json'))=={r['entry'] for r in origin}
    for r in origin:
        assert r['state'][124]==0
        masters.setdefault(r['master'],set()).add(r['split'])
    assert all(len(z)==1 for z in masters.values())
    t=base()
    import ctx8
    t.access.load_dev()
    roles=t.read(LOG/t.access.NIGHT/'roles.gz')
    protected={str(i) for group in roles.values() for row in group for i in row[2:]}
    seen=set()
    for seed in range(4294920000,4294930240):
        z=ctx8.identity(seed)
        aliases=set(map(str,(seed,z['master'],z['low32'])))
        assert len(aliases)==3 and not (seen|protected)&aliases
        seen.update(aliases)
    assert all(ctx8.identity(r['seed'])['master']==r['master'] for r in origin)
    del roles
    # Native prefix equality for an independently drawn set of training worlds.
    import orjson
    probe=t.b.Probe('g3')
    sample=sorted(range(len(origin)),key=lambda k:number('review',origin[k]['entry']))[:128]
    try:
        for i in sample:
            r=origin[i]
            seed=r['seed']
            path=LOG/f'rep12j-hard-learn/first/sources/train/{seed-seed%8}.json.gz'
            w=orjson.loads(gzip.decompress(path.read_bytes()))['worlds'][seed%8]
            fs=w['settled'][r['slot']]
            assert w['world']==seed and fs['entry_step']==r['offset']
            f,=probe(seed=seed,prefix=w['tape'][:r['offset']],init=True)
            assert sha(t.raw(f))==r['public']
    finally:probe.close()
    mapping={}
    for f in root.glob('*.jsonl'):
        for line in f.read_bytes().splitlines():
            rec=json.loads(line)
            if rec['i'] in sample:mapping[rec['i']]=rec
    db=np.load(OUT/'enhanced/sim.npz')
    X,Y,F,ix=[db[k] for k in ('X','y','fee','origin')]
    positions=defaultdict(dict)
    for j in np.flatnonzero(np.isin(ix[:,0],sample)):
        i,p,k,n=map(int,ix[j])
        positions[i,p][k]=(n,j)
    count=Counter()
    at=[];prices=[]
    with service('reader',spec['L']['weights']['G']) as h:
        for i in sample:
            rec=mapping[i]
            args=[rec['salt'],i,len(rec['L'])]
            for l in rec['L']:
                d0=dict(zip(L,l,strict=True))
                phase=d0['phase']
                z=positions[i,phase]
                args.extend([d0[k] for k in ('chosen','salt','word','length')]+[len(z)])
                for k,(n,j) in z.items():args.extend([k,n])
            ans=send(h,'attest',origin[i],*args)
            for p,n,c in ans['M']:
                assert n==rec['L'][p][2] and c==rec['L'][p][10]
                count['menus']+=1
            for p,k,fee,total,price,draw,turn,*vec in ans.get('F',[]):
                n,j=positions[i,p][k]
                assert fee==F[j] and np.float32(total/n)==Y[j]
                assert np.array_equal(np.array(vec,dtype='u4').view('f4'),X[j])
                count['tickets']+=n;count['labels']+=1
                count['turn']+=turn;count['inner']+=int(p>0)
                count['draw']+=int(draw!=0 and not turn)
                count['paid']+=int(fee>0)
                at.append(j);prices.append(price/1000)
    mo=m.restore(OUT/spec['L']['weights']['G']/'C.pt')
    with m.torch.no_grad():pred=mo(m.torch.tensor(X[at])).clamp_min(0).numpy()
    diff=float(abs(pred-prices).max())
    assert diff<.002 and min(count[k] for k in ('turn','inner','draw','paid'))>0
    print('review',dict(count),diff,flush=True)
    del X,Y,F,db,ix
    out=[]
    for name,data in [('enhancedNet','enhanced'),('simple','real'),('small','quarter')]:
        mo=m.restore(OUT/name/'C.pt')
        ds=m.Samples(OUT/data)
        index=ds.subset(2)
        pred=m.predict(mo,ds,2)[:,0]
        stats=m.evaluate(ds.view(2),pred,ds.y[index],ds.fee[index])[0]
        out.append(dict(model=name,train_menus=len(ds.groups[0]),test_menus=len(ds.groups[2]),**stats))
        print(name,stats['regret'],stats['mae'])
        del ds
    table('TEST.csv',out)
    save(DOC/'LABELS.json',dict(worlds=len(masters),prefix=len(sample),calibration=diff,**count))
if __name__=='__main__':attestation()
