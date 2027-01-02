"""One locked internal evaluation. The sample-bank dimension is never averaged before loss."""
from learn13 import *
from wire13 import perturb,altered
from collections import Counter
import deal13
from statistics import fmean
TAGS=['H0','H1','H4','H16','M16','Hpool','Hshuffle','Hoff','Hswap']
def order(q,N):
    for i in range(0,q.size,N):yield np.arange(i,min(i+N,q.size))
def switches(a,b):
    return torch.stack([(a[k]-b[k]).abs().flatten(1).mean(1)for k in ['z','r']],1)
def fullpath(q,h):
    out={}
    for k in [0,1,4,16]:
        t=time.perf_counter()
        for ix in order(q,128):
            x=q.args(ix,k,domain=13003)
            h(x)
        out[k]=(time.perf_counter()-t)/q.size
    return out
def exact(q,h):
    answer=[]
    # Cost-bounded small support. Instance combinations, not equiprobable card types.
    for i in range(q.size):
        n=int(q.tab['cnt'][i]);k=int(q.tab['take'][i])
        size=math.comb(n,k)
        if not q.tab['valid'][i]or not 2<=size<=32:continue
        pool=q.tab['pop'][i,:n]
        hh=np.tile(q.tab['fix'][i],(1,size,1))
        hh[0,:,-k:]=list(itertools.combinations(pool,k))
        x=q.args([i]);x['hands']=torch.from_numpy(hh).long()
        pred=h(x,weight=torch.full((1,size),1/size))[1].item()
        answer.append([i,size,pred])
    return answer
@torch.inference_mode()
def predict():
    torch.set_num_threads(3);torch.use_deterministic_algorithms(True)
    a=stage('models');check(a['code']);d=stage('design')
    assert digest(W/'design.json')==a['design']and stage('wire')['models']==digest(W/'models.json')
    guard(90000000)
    q,meta,y=data('report',True)
    assert len({(r[1],r[0])for r in meta})==len(meta)
    banks=d['banks'];seeds=d['seeds'];costs=[]
    out=np.zeros((len(meta),len(seeds),len(banks),len(TAGS)),np.float32)
    probes=np.zeros((len(meta),len(seeds),len(banks),4,2),np.float32)
    cold=[];small=[];proof=[]
    for z,seed in enumerate(seeds):
        h=load('H',seed);m=load('M',seed)
        for u,domain in enumerate(banks):
            t=time.perf_counter();finger=hashlib.sha256()
            for ix in order(q,128):
                b=q.args(ix,16,domain=domain)
                finger.update(b['hands'].numpy().tobytes())
                curve=h.progressive(b)
                ref=h(b,inspect=True);mar=m(b,marginal=True)[1]
                torch.testing.assert_close(curve[:,3],ref['y'],atol=.0003,rtol=.00002)
                alt=[h(b,marginal=True,inspect=True),h(altered(b,hands=perturb(b['hands'])),inspect=True),
                     h(b,mode='off',inspect=True),h(b,mode='swap',inspect=True)]
                for row in alt[-2:]:assert torch.equal(row['z'],ref['z'])
                assert torch.equal(ref['y0'][~b['valid']],ref['y'][~b['valid']])
                out[ix,z,u]=torch.cat([curve,mar[:,None],*[x['y'][:,None]for x in alt]],1).numpy()
                probes[ix,z,u]=torch.stack([switches(x,ref)for x in alt],1).numpy()
            if z:assert finger.hexdigest()==proof[u]
            else:proof.append(finger.hexdigest())
            print(seed,domain,round(time.perf_counter()-t,2),flush=True)
        costs.append(fullpath(q,h));small.append(exact(q,h))
    assert np.isfinite(out).all() and len(set(proof))==len(banks)
    assert np.all(out[:,:,:,0]==out[:,:,:1,0])
    cases=[]
    for j,(c,o,k,i)in enumerate(meta):
        n=int(q.tab['cnt'][j]);t=int(q.tab['take'][j])
        cases.append(dict(cell=c,owner=o,uid=sig([k,i]),y=int(y[j]),status=q.reasons[j],
            combinations=math.comb(n,t) if q.reasons[j]=='ok' else 0,
            mechanisms=[name for name,w in zip(NAMES,q.tab['w'][j,...,0].max(0))if w],
            runs=[dict(seed=seed,zero=float(out[j,z,0,0]),hands=out[j,z,:,3].tolist(),marg=out[j,z,:,4].tolist())for z,seed in enumerate(seeds)]))
    path=W/'predictions.jsonl';put(path,b''.join(raw(v)+b'\n'for v in cases))
    dest=W/'natural.npz';buffer=io.BytesIO()
    np.savez_compressed(buffer,pred=out,probes=probes,y=y.numpy())
    put(dest,buffer.getvalue());save(W/'small.gz',small)
    freeze('scored',verification=digest(W/'wire.json'),natural=digest(dest),jsonl=digest(path),exact=digest(W/'small.gz'),
           tags=TAGS,seeds=seeds,banks=banks,ordered_samples=proof,counts=Counter(q.reasons),cold=costs,
           elapsed=q.tick,read=digest(W/'data_report.json'),code=code('wire13.py','score13.py'))
def readback():
    s=stage('scored');assert s['natural']==digest(W/'natural.npz') and s['jsonl']==digest(W/'predictions.jsonl')
    with np.load(W/'natural.npz',allow_pickle=False) as z:
        p,y,v=z['pred'].astype(float),z['y'].astype(float),z['probes']
    rows=[orjson.loads(line)for line in (W/'predictions.jsonl').read_bytes().splitlines()]
    assert len(rows)==len(y)==len({(r['owner'],r['cell'])for r in rows})
    return s,rows,p,y,v
def describe():
    s,rows,p,y,v=readback()
    sub=np.array([q['status']=='ok'for q in rows])
    err=p-y[:,None,None,None]
    loss=(err**2).mean((1,2));byseed=(err**2).mean((0,2));means=loss.mean(0)
    summary=dict(mse=means,byseed=byseed,mae=np.abs(err).mean((0,1,2)),bias=err.mean((0,1,2)),rmse=np.sqrt(means),
         bank_sd=p.std(2,ddof=1).mean((0,1)),neg=int((y<0).sum()),negative_mse=loss[y<0].mean(0),
         abs_change=np.abs(p-p[:,:,:,[3]]).mean((0,1,2)),readout=v.mean((0,1,2)))
    cells={};support=[]
    for c in CELLS:
        mask=np.array([q['cell']==c for q in rows]);use=sub&mask
        support.append(loss[use].mean(0))
        cells[c]=dict(n=int(mask.sum()),ok=int(use.sum()),mse=loss[mask].mean(0),support=support[-1],
            reason=Counter(r['status']for r in rows if r['cell']==c),
            windows=Counter(n for r in rows if r['cell']==c for n in r['mechanisms']),
            nonconstant=sum(r['combinations']>1 for r in rows if r['cell']==c),
            banks=[int(use.sum())*k for k in (1,4,16)])
    summary['macro_supported']=np.mean(support,0)
    owners,ids=np.unique([r['owner']for r in rows],return_inverse=True)
    slots=np.array([CELLS.index(r['cell'])for r in rows]);u=len(owners)
    table=np.zeros((u,4,4))
    table[ids,slots,:]=np.stack((np.ones(len(y)),loss[:,3]-loss[:,0],loss[:,3]-loss[:,4],loss[:,4]-loss[:,0]),1)
    rng=np.random.default_rng(13077);boot=[]
    for j in range(125):
        counts=rng.multinomial(u,np.full(u,1/u),size=32)
        sums=(counts@table.reshape(u,-1)).reshape(32,4,4)
        boot.extend((sums[:,:,1:]/sums[:,:,:1]).mean(1))
    ci=np.quantile(boot,[.025,.975],axis=0).T.tolist()
    small=[]
    for z,items in enumerate(read(W/'small.gz')):
        ss=[]
        for i,n,x in items:ss.append([(x-y[i])**2,((p[i,z,:,3]-y[i])**2).mean(),(p[i,z,0,0]-y[i])**2])
        if ss:small.append((len(ss),np.mean(ss,0)))
    print('MSE',means,'by seed',byseed[:,:5],'CI',ci,'owners',u,'support',summary['macro_supported'],'exact',small)
    freeze('natural_results',stats=summary,cells=cells,small=small,owners=u,ci=ci,boot=4000,source=digest(W/'scored.json'))
