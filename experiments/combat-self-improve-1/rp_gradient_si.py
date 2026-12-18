"""Independent learner. Regenerate row pairs and TD recursion, then reperform every update."""
from learn_si import *
import arena
def draw_rows(rows,raw,gen):
    ids=[];base=0
    for r in raw:
        ids.append(range(base,base+r['C']));base+=r['C']
    columns=[]
    for room in ('Elite','Boss'):
        for source,width in [('natural',40),('persistent',20),('open',20)]:
            candidates=[ix for ix,t in zip(ids,rows) if t['room']==room and t['source']==source and ix]
            assert candidates
            columns.extend([candidates]*width)
    assert TIERS[0]=='Elite'
    u=gen.random(256*320).reshape(-1,2)
    out=np.empty((256,160),dtype=np.int32)
    for i,(a,b) in enumerate(u):
        slots=columns[i%160];choices=slots[int(a*len(slots))]
        out.flat[i]=choices[int(b*len(choices))]
    return out
def targets(raw,meta,w):
    seq=[]
    for j,r in enumerate(raw):
        q=len(seq);n=r['C']
        if not n:continue
        assert r['win']==int(r['Y']>0)
        values=[float(r['Y'])]*n
        for k in range(n-2,-1,-1):values[k]=.7*values[k+1]+.3*w[q+k+1]
        for k,v in enumerate(values):
            assert meta[q+k,0]==j and meta[q+k,1]==k and meta[q+k,5]==r['Y']
            seq.append(meta[q+k,4]-v)
    assert len(seq)==len(w)
    return np.asarray(seq,'f4')
def apply(d,m,opt,draw,y):
    m.train();scores=[]
    for ix,v in zip(draw,y,strict=True):
        assert opt.param_groups[0]['lr']==.00005
        opt.zero_grad(set_to_none=True)
        loss=(m(*nn.Data.batch(d,ix))-torch.as_tensor(v,device='cuda')).square().mean()/64.
        loss.backward()
        norm=torch.nn.utils.clip_grad_norm_(m.parameters(),max_norm=10)
        opt.step();scores.append(torch.stack([loss.detach(),norm]))
    return torch.stack(scores).cpu().numpy()
@torch.random.fork_rng(devices=[])
def cold(d,ref,m,raw):
    vals=d.predict(m)
    lane=arena.nv.Lane('O96','compact');net=lane.sc.model;lane.clock=Counter()
    assert net is lane.reference_forward.__self__
    for k,v in type(net)(40).named_children():setattr(net,k,v)
    net.load_state_dict(nn.load_torch(ref)['weights'],strict=True);net.eval()
    assert arena.tensor_id(net)==nn.tensors(m)
    errs=[]
    for j in sorted((i for i,r in enumerate(raw) if r['C']),key=lambda j:key('cpu',raw[j]['entry']))[:12]:
        x=load(raw[j]['packet'])['a']['world']
        obs=lane.compact_values([b for _,b in x['settled'][0]['cs']],x['audit_root_public']['deck'])
        z=d.offset[j];errs.extend(abs(vals[z:z+len(obs)]-np.asarray(obs)))
    assert max(errs)<.001
    return [len(errs),float(max(errs))]
def verify(mode,g):
    nn.setup();gc.disable();tick=time.perf_counter();dev=nn.Data()
    p=path(mode,g);tr=read(p/'learn.json');cfg=load(tr['plan']);rows=order(mode,g)
    assert cfg['proof']==pin(p/'certified.json') and cfg['generation']==g
    certified=load(cfg['proof']);chains={};metrics=[];digests={}
    dev0,metric=nn.predict(dev,hydrate(WEIGHT['ckpt'],TRAIN[0])[0])
    assert abs(metric['balanced']-WEIGHT['score'])<1e-4
    assert len({x['env'] for x in rows})==len(rows)
    for arm in ('F' if g==1 else 'FS'):
        for seed in seeds(mode):
            safe(True);name=tag(arm,g,seed)
            src=W if g==1 or arm=='F' else tag(arm,g-1,seed)
            raw=load(certified['proof'][src]);d=Pool(cfg['inputs'][src],rows)
            prev=preceding(mode,g,arm,seed)
            expected=WEIGHT['hash'] if src==W else nn.load_torch(prev)['hash']
            for t,r in zip(rows,raw,strict=True):
                lineage(t,r,g,src,expected)
                assert r['packet']['path'].endswith('/raw/'+src+'/'+str(r['entry'])+'.gz')
            if src not in digests:
                # Re-encode directly from the signed native tapes in a separate process.
                check=work()/'input.npz'
                pack(p,raw,rows,g,src,expected,check)
                with np.load(check) as rebuilt,np.load(open_pin(cfg['inputs'][src])) as f:
                    assert set(f)==set(rebuilt) and all(np.array_equal(f[k],rebuilt[k]) for k in f)
                digests[src]=pin(check)
            m,opt,gen,step=hydrate(prev,seed)
            # Independent counter advancement also checks that the sampler was not reset.
            other=rng(seed);other.bit_generator.advance(step*320)
            assert other.bit_generator.state==gen.bit_generator.state
            assert step==(g-1)*cfg['steps']
            receipts=[v for v in map(load,tr['blocks']) if v['name']==name]
            assert len(receipts)*256==tr['steps']
            if g==2 and arm=='S':
                # Independent, uninterrupted path through the first generation boundary.
                prev_p=path(mode,1);original=done(mode,1)
                first_rows=order(mode,1);init=load(original['plan'])
                hh=load(load(init['proof'])['proof'][W]);dd=Pool(init['inputs'][W],first_rows)
                mm,oo,gg,j=hydrate(WEIGHT['ckpt'],seed)
                for _ in range(0,init['steps'],256):
                    ix=draw_rows(first_rows,hh,gg)
                    apply(dd,mm,oo,ix,targets(hh,dd.meta,dd.predict(mm))[ix]);j+=256
                assert fingerprint(mm,oo,gg,j)==fingerprint(m,opt,gen,step)
                m,opt,gen,step=mm,oo,gg,j
            count=np.zeros(len(d.meta),dtype='i8')
            for z in receipts:
                q=time.perf_counter()
                assert z['producer']==src and z['source']==prev and z['plan']==tr['plan']
                assert fingerprint(m,opt,gen,step)==z['before']
                draw=draw_rows(rows,raw,gen)
                w=d.predict(m);y=targets(raw,d.meta,w)[draw]
                count+=np.bincount(draw.flatten(),minlength=len(count))
                with np.load(open_pin(z['data'])) as f:
                    for k,v in [('w',w),('target',y),('draw',draw)]:assert np.array_equal(f[k],v),k
                    stats=apply(d,m,opt,draw,y)
                    assert np.array_equal(stats,f['stats'])
                    step+=256;assert fingerprint(m,opt,gen,step)==z['after']
                    prev=z['ref'];assert fingerprint(*hydrate(prev,seed))==z['after']
                    if z['dev']:
                        vals,qdev=nn.predict(dev,m)
                        assert np.array_equal(vals,f['pred']) and abs(qdev['balanced']-z['dev']['balanced'])<1.e-9
                    metrics.append(dict(name=name,step=step,loss=float(stats[:,0].mean()),grad=float(stats[:,1].mean()),
                        peak_norm=float(stats[:,1].max()),clip=int((stats[:,1]>10).sum()),mean_target=float(y.mean()),sd=float(y.std()),
                        negative=int((y<0).sum()),cpu=cold(d,prev,m,raw),digest=nn.digest(draw),seconds=time.perf_counter()-q))
            assert prev==tr['final'][name]['ref'] and step==g*tr['steps']
            stamp=fingerprint(m,opt,gen,step)
            assert tr['final'][name]['stamp']==stamp
            if g==1:assert tr['fork'][name+'/F']==tr['fork'][name+'/S']==tr['final'][name]
            chains[name]=dict(ref=prev,stamp=stamp,producer=src,count=nn.digest(count))
            print('verified',name,step,round(time.perf_counter()-tick,2),flush=True)
    assert set(chains)==set(tr['final'])
    file='gradient-extra.json' if 'check' in sys.argv else 'gradient.json'
    print(put(p/file,dict(source=pin(p/'learn.json'),metrics=metrics,chains=chains,seconds=time.perf_counter()-tick,
         resumed=g==2,initial=metric,rebuilt=digests)))
if __name__=='__main__':verify(sys.argv[1],int(sys.argv[2]))
