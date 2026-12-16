"""Locked source-balanced training on keys common to N and H. No confirmation loading in fitting."""
from rp_blind8 import *
from dataset8 import (sample8,targets,index_set,scale8,devscore,build_data,diagnostics)
from risk8 import (ARMS,HIGH_ARMS,model,torch,np,public8,assemble,Batch8,BuildEncoder,
    initial_roster,objective,estimate,infer,load_models,predict8,packed,moment)
from rp_train7 import snapshot,PRIOR_MODEL
from collections import defaultdict
import math
CACHE=JOB/'model'
FIT=CACHE/'selection.json.gz'
FROZEN=CACHE/'corpus.json.gz'

def atlas8():
    reg={}
    for row in fast(ENG/'accepted.json')['rows']:
        e=row['enemy']
        reg[e]=dict(initial_roster(row['starts']),region=row['reg'],engineering_keys=2)
    assert len(reg)==24
    return reg

def source_weights():
    sel=read(PRIOR_MODEL)['best']['BV64-PROGRESS']
    earlier=fast(OLDOUT/'training.json.gz')['meta']['mapping']
    assert earlier['prior']==sel and earlier['ref']['sha256']==sha(PRIOR_MODEL)
    raw=torch.load(open_pin(sel['file']),weights_only=True,map_location='cpu')
    assert raw['role']=='BV64-PROGRESS' and raw['step']==sel['step']
    old=raw['weights']
    keys=list(BuildEncoder().state_dict())
    assert keys==earlier['encoder']
    copied={k:old[k] for k in keys}
    return copied,dict(prior=sel,mapping=keys,model=earlier['ref'],domains=earlier['domains'])

def models(rules,device):
    old,transfer=source_weights()
    nets={}
    for arm in ARMS:
        torch.manual_seed(rules['seed'])
        net=model(arm)
        if arm=='V999-T':
            state=net.state_dict()
            for k,v in old.items():
                assert state[k].shape==v.shape
                state[k]=v
            net.load_state_dict(state,strict=True)
        nets[arm]=net.to(device)
    d={k:v.state_dict() for k,v in nets.items()}
    for k,v in d['V999'].items():
        assert torch.equal(v,d['V7'][k]) and torch.equal(v,d['N2'][k])
        if k not in old:
            assert torch.equal(v,d['V999-T'][k])
    return nets,transfer

def data8(limited=False):
    join=fast(JOIN)
    p=fast(PACK)
    assert join['pack']==pin(PACK)
    normal={b['task']:b for b in join['rows']}
    rows={'train':[],'dev':[]}
    refs={}
    if not limited:
        assert fast(PASS)['expand']
        closed=fast(donefile('train'))
        p['units']['train']=gettasks('train')
        assert closed['complete'] and closed['plan']==sig(p['units']['train'])
        refs=closed['refs']
    for g in rows:
        for t in p['units'][g]:
            key=sig(t)
            b=normal[key]
            assert b['t']==t
            if g=='train':
                if limited:
                    if not paths(t)[1].exists():
                        continue
                    ref=pin(paths(t)[1])
                else:
                    ref=refs[key]
                    if ref['path'].endswith('.missing'):continue
                block=fast(open_pin(ref))
                assert block['t']==t and block['config']==sig(config8(find(t['id']),t))
                b.update(H=block['rows'],receipt=ref['sha256'],payload=block['payload']['sha256'])
            rows[g].append(b)
            if limited and len(rows[g])>=20:
                break
    return rows

def catalog8(tasks):
    return {key:{k:v for k,v in find(key).items() if k!='public'} for key in sorted({t['id'] for t in tasks})}

def freeze_data():
    assert not FIT.exists() and not LOCK.exists()
    assert not any((DATA/g).exists() for g in fast(TEST)['units'])
    rules=fast(TEST)['rules']
    if FROZEN.exists():
        return fast(FROZEN)
    data=data8()
    y,group,_=index_set(data['train'],True)
    stream=sample8(group,rules)
    assert len(np.unique(stream[:rules['check']]))==len(y)
    count=np.bincount(stream.ravel())
    assert count.min()>=1
    dev=sorted({v['t']['seed'] for v in data['dev']})
    assert not set(dev)&set(group)
    cfg=dict(when=now().isoformat(),rules=rules,approval=pin(PASS),blind=pin(TEST),train=pin(donefile('train')),
        join=pin(JOIN),worlds=sorted(group),dev=dev,scale=scale8(y),rows=len(y),
        stream=sha256(stream.tobytes()).hexdigest(),hits=count.tolist(),atlas=atlas8())
    out=dict(data=data,meta=cfg)
    put5(FROZEN,out)
    return out

def setup():
    torch.set_num_threads(1)
    torch.backends.cuda.matmul.allow_tf32=False
    torch.backends.cudnn.allow_tf32=False
    return 'cuda' if torch.cuda.is_available() else 'cpu'

def restore(arm,ref,device):
    raw=torch.load(open_pin(ref),weights_only=True,map_location='cpu')
    assert raw['arm']==arm
    net=model(arm)
    net.load_state_dict(raw['state'],strict=True)
    return net.to(device).eval()

def tail_slice(y,device):
    n=math.ceil(len(y)*.01)
    keep=np.zeros(len(y),np.float32)
    keep[np.argsort(-y[:,5],kind='stable')[:n]]=1.
    return torch.tensor(keep,device=device)

def smoke():
    gate(500000000)
    device=setup()
    rules=fast(TEST)['rules']
    net,transfer=models(rules,device)
    rows=data8(True)['train']
    assert len(rows)>=8
    db=catalog8([b['t'] for b in rows])
    pack,ix,y,_,raw=build_data(db,rows,atlas8(),device,True)
    scale=scale8(raw)
    test={}
    # Eight unique keys for overfit. Test the scalar resource control separately for finite gradients.
    for arm,n in net.items():
        high=arm in HIGH_ARMS
        feats=pack[high].get(ix[high].unique()[:8])
        j=torch.stack([(ix[high]==i).nonzero()[0,0] for i in ix[high].unique()[:8]])
        opt=torch.optim.AdamW(n.parameters(),lr=.001)
        hist=[]
        for i in range(101):
            opt.zero_grad(set_to_none=True)
            o=n(*feats)
            loss=objective(arm,o,y[j],scale,rules['ratio'])
            hist.append(float(loss.detach()))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(n.parameters(),2.,error_if_nonfinite=True)
            opt.step()
        if arm!='resource':
            assert min(hist[-10:])<hist[0],(arm,hist[0],hist[-1])
        test[arm]=[hist[0],hist[-1],min(hist)]
    # Discard parameters. All supervised arms start from their designated identical seeds again.
    print(test,flush=True)
    print(put5(CACHE/'smoke.json',dict(losses=test,device=device,scale=scale,rows=[b['task'] for b in rows])))

def train():
    gate(900000000)
    device=setup()
    assert (CACHE/'smoke.json').exists()
    start=time.time()
    d=freeze_data()
    rules=d['meta']['rules']
    atlas=d['meta']['atlas']
    scale=d['meta']['scale']
    db=catalog8([v['t'] for group in d['data'].values() for v in group])
    tr=build_data(db,d['data']['train'],atlas,device,True)
    dev=build_data(db,d['data']['dev'],atlas,device,False)
    pack,ix,y,groups8,raw=tr
    stream=sample8(groups8,rules)
    assert sha256(stream.tobytes()).hexdigest()==d['meta']['stream']
    batches=torch.tensor(stream,device=device)
    top=tail_slice(raw,device)
    nets,transfer=models(rules,device)
    meta=dict(frozen=pin(FROZEN),smoke=pin(CACHE/'smoke.json'),device=device,transfer=transfer,
        ablation='N2 auxiliary arm. Same scale, streams, architecture and optimization as V999. Normal HP features and outcomes.',
        torch=str(torch.__version__),states=[pack[h].encoded for h in (False,True)],prepare=time.time()-start)
    dest=CACHE/str(time.time_ns())
    dest.mkdir()
    opts={a:torch.optim.AdamW(n.parameters(),lr=rules['lr'],weight_decay=rules['wd'],foreach=True)
          for a,n in nets.items()}
    print('begin',device,len(y),scale,len(groups8),meta['states'],flush=True)
    best={}
    curve=[]
    exposure={a:torch.zeros(3,device=device,dtype=torch.float64) for a in HIGH_ARMS}
    for j in range(0,rules['steps'],rules['check']):
        gate(300000000)
        tic=time.time()
        for net in nets.values():net.train()
        norms=defaultdict(list)
        for v in batches[j:j+rules['check']]:
            features={h:pack[h].get(ix[h][v]) for h in pack}
            truth=y[v]
            for arm,net in nets.items():
                opt=opts[arm]
                opt.zero_grad(set_to_none=True)
                o=net(*features[arm in HIGH_ARMS])
                total=objective(arm,o,truth,scale,rules['ratio'])
                if arm in HIGH_ARMS:
                    q=moment(o.detach())[1]
                    sq=(q-(truth[:,5]/scale).square()).square()
                    exposure[arm]+=torch.stack((sq.sum(),(sq*top[v]).sum(),(sq*(truth[:,5]==999)).sum()))
                total.backward()
                norms[arm].append(torch.nn.utils.clip_grad_norm_(net.parameters(),rules['clip'],foreach=True).detach())
                opt.step()
        end=j+rules['check']
        met={}
        for arm,n in nets.items():
            g=torch.stack(norms[arm])
            assert torch.isfinite(g).all()
            m=devscore(n,arm,dev,d['data']['dev'],scale)
            met[arm]=dict(m,grad=float(g.mean()))
            if arm in HIGH_ARMS:
                met[arm].update(diagnostics(n,arm,tr,scale))
            if arm not in best or m['selected_hp']<best[arm]['dev']['selected_hp']:
                best[arm]=dict(step=end,dev=m,weights=snapshot(arm,n,end,dest))
        step=dict(step=end,elapsed=time.time()-tic,dev=met)
        curve.append(step)
        put5(dest/f'{end}.json',dict(step=step,best=best))
        print(end,[round(v['selected_hp'],3) for v in met.values()],round(step['elapsed'],2),flush=True)
    tails={}
    for a,x in exposure.items():
        tot,top1,death=x.tolist()
        tails[a]=dict(top1=top1/tot,death=death/tot)
    print(put5(FIT,dict(meta=meta,curve=curve,best=best,loss_share=tails,wall=time.time()-start,at=now().isoformat())))

def predictions():
    gate(500000000)
    setup()
    blind=fast(TEST)
    assert not any((DATA/g).exists() for g in blind['units'])
    d=fast(FROZEN)
    chosen=fast(FIT)
    assert chosen['meta']['frozen']==pin(FROZEN)
    nets={arm:restore(arm,chosen['best'][arm]['weights'],'cpu') for arm in ARMS}
    bundle=CACHE/'models.npz'
    if not bundle.exists():
        tmp=bundle.with_suffix('.stage')
        with tmp.open('xb') as f:
            np.savez_compressed(f,**{a+'/'+k:w.cpu().numpy() for a,n in nets.items() for k,w in n.state_dict().items()})
        tmp.rename(bundle)
    again=load_models(bundle,'cpu')
    for a in nets:
        assert all(torch.equal(w,again[a].state_dict()[k]) for k,w in nets[a].state_dict().items())
    tasks=sum(blind['units'].values(),[])+fast(PACK)['units']['targetA']
    db=catalog8(tasks)
    meta=d['meta']
    rows=predict8(again,db,tasks,meta['atlas'],'cpu',meta['scale'])
    y=put5(LOCK,dict(time=now().isoformat(),rows=rows,blind=pin(TEST),fit=pin(FIT),weights=pin(bundle),
        inputs={k:sig(v) for k,v in db.items()},atlas=sig(meta['atlas'])))
    print(len(rows),y,flush=True)
if __name__=='__main__':
    for name in sys.argv[1:]:
        {'smoke':smoke,'train':train,'lock':predictions}[name]()
