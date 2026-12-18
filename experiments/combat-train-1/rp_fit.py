"""One writer. A block is committed only by its final receipt. Replay skips complete blocks."""
from pools import *
from time import perf_counter as clock
TRAIN=R/'train'
def restore(ref,arm,name,step,plan):
    x=load_torch(ref);width=x['width']
    assert width==arm.split('-')[0]
    m=wide.architecture(width);m.load_state_dict(x['weights']);efficient(m.cuda())
    opt=optimizer(m)
    if step:
        assert x['plan']==plan and x['step']==step and x['name']==name
        opt.load_state_dict(x['opt'])
        torch.set_rng_state(x['cpu']);torch.cuda.set_rng_state(x['cuda'])
    assert x['hash']==tensors(m)
    return m,opt,x['hash']
def check(ref,name,pos,plan,prev):
    a=read(open_pin(ref))
    assert (a['name'],a['stop'],a['plan'],a['source'])==(name,pos,plan,prev)
    for k in ('ckpt','evidence'):open_pin(a[k])
    return a['ckpt']
def block(d,draw,m,opt,name,arm,start,before,prev,plan,lr,score):
    guard(250000000);tick=clock()
    dest=TRAIN/name/f'{start+256:05d}'
    sub=dest/str(time.time_ns())
    y,w,ix=d.target(m,arm,draw)
    assert tensors(m)==before
    refresh=clock()-tick
    t=clock();stats=update(d,m,opt,draw,y,lr);after=tensors(m)
    train=clock()-t
    t=clock();gap=spread(m)
    if '160' in name:assert gap>0
    dev=None;proof=dict(stats=stats)
    if score:
        proof['dev'],dev=predict(d,m)
    if w is not None:proof['frozen']=w
    evaluation=clock()-t
    t=clock()
    checkpoint=save_torch(sub/'state.pt',dict(plan=plan,width=arm.split('-')[0],name=name,step=start+256,
                    hash=after,weights=m.state_dict(),opt=opt.state_dict(),cpu=torch.get_rng_state(),cuda=torch.cuda.get_rng_state()))
    evidence=put_np(sub/'data.npz',**proof)
    record=dict(name=name,start=start,stop=start+256,plan=plan,source=prev,before=before,after=after,ckpt=checkpoint,
        evidence=evidence,draw=digest(d.ids[draw].astype('i4')),target=digest(y),learning=digest(lr),
        successor=None if ix is None else digest(ix),n=0 if ix is None else len(ix),loss=stats[:,0].mean(),
        clip=int((stats[:,1]>10).sum()),spread=gap,dev=dev,refresh=refresh,training=train,evaluation=evaluation,
        write=clock()-t,wall=clock()-tick,at=stamp(),peak=torch.cuda.max_memory_allocated())
    ref=put(dest/'block.json',record)
    return checkpoint,after,ref
def main():
    guard();setup();t=clock()
    q=read(LOCK);plan=pin(LOCK);verify_code(q['code'])
    n=q['level']['updates'];d=Data();offset=0;refs=[]
    with np.load(open_pin(q['sequence'])) as inp:
        rates=inp['lr'];assert np.array_equal(rates,schedule(n))
        draws={s:d.local[inp[str(s)]] for s in SEEDS}
    assert all(v.shape==(n,160) and v.min()>=0 and v.max()<d.n for v in draws.values())
    assert q['points']==points(n)
    states={};print('ready',round(clock()-t,2),flush=True)
    for pos in range(0,n,256):
        for s in SEEDS:
            for arm in ARMS:
                name=f'{s}-{arm}';p=TRAIN/name/f'{pos+256:05d}'/'block.json'
                m,opt,h,prev=states.get(name,(None,None,None,q['initial'][arm.split('-')[0]]))
                if p.exists():
                    ref=pin(p);states[name]=(None,None,None,check(ref,name,pos+256,plan,prev))
                else:
                    if m is None:m,opt,h=restore(prev,arm,name,pos,plan)
                    ck,h,ref=block(d,draws[s][pos:pos+256],m,opt,name,arm,pos,h,prev,plan,
                                  rates[pos:pos+256],pos+256 in q['points'])
                    states[name]=(m,opt,h,ck)
                refs.append(ref)
        print('all12',pos+256,n,round(clock()-t,1),round(remain()),free(),flush=True)
    print(put(R/'trained.json',dict(plan=plan,all=refs,elapsed=clock()-t,done=stamp(),
          reserved=torch.cuda.max_memory_reserved(),peak=torch.cuda.max_memory_allocated())),flush=True)
if __name__=='__main__':main()
