"""Replay all optimization steps. Split in half, serializing the full training state."""
from train1 import *
from audit1 import recalc,redo,curve
import arena
def replay(d,dev,draw,lr,y,name,mid):
    m,opt=model_at(WEIGHT['ckpt'])
    runs=[]
    for i,(batch,truth,rate) in enumerate(zip(draw,y,lr,strict=True)):
        if i==128:
            pred,_=nn.predict(dev,m)
            mid.append(curve(name,i,pred,dev))
            f=io.BytesIO()
            torch.save([m.state_dict(),opt.state_dict(),torch.get_rng_state(),torch.cuda.get_rng_state()],f)
            a=nn.tensors(m);del m,opt
            m,opt=model_at(WEIGHT['ckpt']);f.seek(0)
            params,state,cpu,gpu=torch.load(f,weights_only=True,map_location='cpu')
            m.load_state_dict(params,strict=True);opt.load_state_dict(state)
            torch.set_rng_state(cpu);torch.cuda.set_rng_state(gpu)
            assert nn.tensors(m)==a
        m.train();opt.param_groups[0]['lr']=float(rate)
        opt.zero_grad(set_to_none=True)
        pred=m(*nn.Data.batch(d,batch))
        actual=torch.as_tensor(truth,device='cuda')
        loss=(pred-actual).square().mean()/64
        loss.backward()
        norm=torch.nn.utils.clip_grad_norm_(m.parameters(),max_norm=10)
        opt.step();runs.append(torch.stack([loss.detach(),norm]))
    return nn.tensors(m),torch.stack(runs).cpu().numpy()
def forward(d,ref,m,vals,examples):
    lane=arena.nv.Lane('O96','compact');net=lane.sc.model
    lane.clock=Counter()
    assert net is lane.reference_forward.__self__
    for k,v in type(net)(40).named_children():setattr(net,k,v)
    net.load_state_dict(nn.load_torch(ref)['weights'],strict=True);net.eval()
    assert arena.tensor_id(net)==nn.tensors(m)
    errors=[]
    for j,x in examples:
        boards=[b for _,b in x['answer']['world']['settled'][0]['cs']]
        obs=lane.compact_values(boards,x['trace']['root']['entry']['deck'])
        a=d.offset[j];target=vals[a:a+len(boards)]
        errors.extend(abs(target-np.asarray(obs)))
    assert max(errors)<.001,(max(errors),errors[:4])
    return dict(cpu_c=len(errors),max_abs=float(max(errors)))
def main(phase):
    safe(True);gc.disable();nn.setup()
    assert not torch.backends.cuda.matmul.allow_tf32 and torch.are_deterministic_algorithms_enabled()
    p=Z/phase
    trained=read(p/'trained.json');cfg=load(trained['plan']);n=cfg['step']
    assert n==256==trained['steps'] and cfg['frozen']==pin(p/'checked.json')
    if phase=='main':
        assert cfg['seeds']==list(TRAIN) and cfg['arms']=='NGE' and locked()['steps']==256
        from scratch_ce1 import verify_locked
        verify_locked()
    d=Pool(phase,cfg['input']);dev=nn.Data();m,opt=model_at(WEIGHT['ckpt'])
    assert not opt.state and nn.tensors(m)==WEIGHT['hash'] and opt.param_groups[0]['weight_decay']==.01
    pred,v=nn.predict(dev,m)
    with np.load(open_pin(cfg['dev'])) as base:assert np.array_equal(pred,base['pred'])
    curves=[curve('W',0,pred,dev)];assert abs(curves[0]['rmse']-WEIGHT['score'])<1.e-4
    w=d.predict(m);labels1=recalc(d.raw,d.meta,w)
    examples=[]
    for room in TIERS:
        examples.extend([(j,load(d.raw[j]['packet'])) for j in [j for j,x in enumerate(d.raw) if x['room']==room and x['C']>=2][:6]])
    check={'W':forward(d,WEIGHT['ckpt'],m,w,examples)}
    out={};rates1=np.r_[np.repeat(1.e-4,128),.000055+.000045*np.cos(np.arange(1,129)*np.pi/128)]
    print('baseline',check,flush=True)
    stream={s:redo(d.raw,s,256) for s in cfg['seeds']}
    for r in trained['blocks']:
        safe(True);q=load(r);ref=q['ref'];ck=nn.load_torch(ref);name=q['name'];s=int(name[1:])
        assert q['source']==WEIGHT['ckpt'] and q['before']==WEIGHT['hash'] and q['start']==0
        assert q['stop']==ck['step']==256 and q['plan']==ck['plan']==trained['plan']
        assert ck['seed']==s and ck['name']==name and ck['hash']==q['after']
        assert all(x['step'].item()==256 for x in ck['opt']['state'].values())
        assert trained['models'][name]==dict(ref=ref,hash=ck['hash'])
        m,opt=model_at(ref)
        assert sum(v.numel() for v in m.parameters())==154673
        z,score=nn.predict(dev,m)
        check[name]=forward(d,ref,m,d.predict(m),examples)
        with np.load(open_pin(q['data'])) as f:
            draw=f['draw'];y=f['truth'];lr=f['lr']
            assert draw.shape==y.shape==(256,160) and np.array_equal(draw,stream[s][name[0]])
            assert np.array_equal(f['w'],w) and np.array_equal(labels1[draw].astype('f4'),y)
            assert np.isfinite(y).all() and np.max(abs(lr-rates1))<1e-18
            assert np.array_equal(z,f['pred']) and abs(score['balanced']-q['dev']['balanced'])<1e-9
            again,stats=replay(d,dev,draw,lr,y,name,curves)
            assert np.array_equal(stats,f['stats']) and again==ck['hash'],(again,ck['hash'])
            curves.append(curve(name,256,z,dev))
            assert abs(score['balanced']-curves[-1]['rmse'])<1e-9
            out[name]=dict(hash=again,draw=nn.digest(draw),TD=nn.digest(y),updates=256,negative=int((y<0).sum()),
                        mean=float(stats[:,0].mean()),max_norm=float(stats[:,1].max()),clip=int((stats[:,1]>10).sum()),wall=q['wall'],gpu=q['gpu_peak'])
        print(name,'verified',flush=True)
    assert set(out)==set(trained['models']) and len(set(v['hash'] for v in out.values()))==len(out)
    if phase=='main':
        report=dict(models=trained['models'],train=pin(p/'trained.json'),cold=check,replay=out,
           C=len(w),usable=int(np.isfinite(labels1).sum()),mask=sig([v['mask'] for v in d.raw]),
           init=cfg['initial'],gpu=torch.cuda.get_device_name(),seeds=cfg['seeds'],checkpoint=256)
        stable(p/'frozen.json',report);table('curves.csv',curves);emit('cold.json',report)
if __name__=='__main__':main(sys.argv[1])
