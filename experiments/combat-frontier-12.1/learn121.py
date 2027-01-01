"""Paired continuation and actual configuration switch, FP32 single-step."""
from data121 import *
from net121 import parent
from train12 import Values,Batch,value_step
import torch.nn.functional as nf
import copy
LR=.00045
STEPS=240
def state(m):
    z=io.BytesIO();torch.save(m.state_dict(),z)
    return z.getvalue()
def rngs(seed):
    return [np.random.default_rng(3210000+j*10000+seed)for j in range(4)]
class Sources:
    def __init__(self,arm):
        self.arm=arm;self.v=Values('train');self.legacy=Batch('ability','train')
        if arm=='C':self.p=Batch('pairs','train')
        else:
            self.t=New('train','time');self.p=New('train','pairs')
    def draw(self,rs):
        v,shared,new,paired=rs
        base=shared.integers(self.legacy.size,size=8)
        if self.arm=='C':
            time=new.integers(self.legacy.size,size=16);pairs=paired.integers(self.p.size//2,size=8)
        else:
            groups=['natural']*4+['Q5','Q6','growth','expiry','used','returning','entry','joint','launch','extra','R1','R2']
            time=np.array([new.choice(self.t.by[g])for g in groups])
            pairs=np.array([paired.choice(self.p.by[g])for g in ('R1','R2','R3','R4')for _ in range(2)])
        return dict(legacy=base,time=time,pairs=pairs)
def div(loss,den):
    return (loss*den).sum()/den.sum().clamp_min(1)
def legacy(m,src,idx):
    x,z,q=[src.arr[k][idx]for k in ('x','z','q')]
    return net.Model.forward(m,x,z,q)
def batch(m,data,seed,step,phase,rs=None,only=False,alter=False,empty=False,mutant='',detail=False):
    # OFF is determined exclusively by the same config used by the N retrain.
    arm=data.arm
    if rs is None:rs=rngs(seed)
    req=data.draw(rs);misc={};denoms={};raw=[];targets={}
    if phase=='joint':
        _,pieces,ix=value_step(m,data.v,rs[0],'KB')
        req['values']=ix
        denominators=[len(ix),12,data.v.arr['zm'][ix].sum(),data.v.arr['tm'][ix].sum(),8]
        for k,t,w,n in zip(('value','value_pair','process','target','variance'),pieces,[1.,.55,.22,.1,.30],denominators):
            if mutant=='erase'and arm=='N'and k=='process':continue
            misc[k]=w*t;denoms[k]=float(n)
    coefficient=.04 if phase=='joint'else 1.
    def oldloss(idx,label,factor):
        r=legacy(m,data.legacy,idx);gold=data.legacy.arr['f'][idx]
        b=nf.binary_cross_entropy_with_logits(r['raw'][:,:,0],gold[:,:,0],reduction='none')
        reg=nf.smooth_l1_loss(r['f'][:,:,1:],gold[:,:,1:3],reduction='none').mean(2)
        for name,term,w in [('hit',b,gold[:,:,3]),('moments',reg,gold[:,:,4])]:
            if mutant=='erase'and arm=='N'and name=='hit':continue
            misc[label+name]=factor*coefficient*div(term,w);denoms[label+name]=float(w.sum())
        raw.append(r['f'])
    oldloss(req['legacy'],'shared',1.)
    ip=(req['pairs'][:,None]*2+np.arange(2)).flatten()
    if arm=='C':
        oldloss(req['time'],'fill',1.)
        guess=legacy(m,data.p,ip)['f'][:,0];goal=data.p.arr['m'][ip]
        raw.append(guess)
    else:
        ix=req['time'];r=data.t.predict(m,ix);truth=data.t.arr['y'][ix]
        valid=r['query'][:,:,2]
        # Every row carries equal weight regardless of its number of queries.
        def root_avg(term,mask):
            return ((term*mask).sum(1)/mask.sum(1).clamp_min(1)).mean()
        b=nf.binary_cross_entropy_with_logits(r['logits'][:,:,0],truth[:,:,0],reduction='none')
        c=nf.smooth_l1_loss(r['new'][:,:,1:],truth[:,:,1:],beta=.25,reduction='none').mean(2)
        binary=torch.tensor([[q['unit']=='binary'for q in data.t.qs[i]]+[False]*(valid.shape[1]-len(data.t.qs[i]))for i in ix])
        for label,t,w in [('event',b,valid),('level',c,valid*(~binary))]:
            misc[label]=coefficient*root_avg(t,w);denoms[label]=float(w.sum())
        a=data.p.predict(m,ip)
        guess=a['new'][:,0];goal=data.p.arr['y'][ip,0]
        raw.extend((r['new'],guess))
        misc['one_side']=coefficient*nf.smooth_l1_loss(guess,goal,beta=.25)
        denoms['one_side']=float(guess.numel())
    raw.extend([guess])
    other=sum(misc.values())
    on=not empty and (arm!='N'or mutant=='leak')
    parts=None
    if on:
        d=guess.view(-1,2,3)
        delta=d[:,0]-d[:,1]
        y=goal.view(-1,2,3);dy=y[:,0]-y[:,1]
        if alter:dy=dy+.375
        if mutant=='reverse':dy=-dy
        if mutant=='detach':delta=delta.detach()
        parts=nf.smooth_l1_loss(delta,dy,beta=.25,reduction='none')
        p4=parts.mean()
        loss=p4 if only else other+.45*coefficient*p4
    else:
        if only:raise ValueError('no ONLY on OFF')
        loss=other
    assert torch.isfinite(loss)
    return loss,dict(other=misc,den=denoms,req=req,raw=raw,parts=parts,w=.45*coefficient)
def update(m,optimizer,data,seed,step,rs,retain=False):
    optimizer.zero_grad(set_to_none=True)
    loss,info=batch(m,data,seed,step,'joint',rs)
    loss.backward()
    grad=float(torch.nn.utils.clip_grad_norm_(m.parameters(),1.))
    if not math.isfinite(grad):raise ValueError('nonfinite gradient')
    optimizer.step()
    return dict(step=step,loss=float(loss.detach()),grad=grad,
        p4=None if info['parts']is None else float(info['parts'].detach().mean()),req=info['req'])
def build(seed,arm):
    torch.use_deterministic_algorithms(True)
    m=parent(seed,arm!='C')
    return m,torch.optim.AdamW(m.parameters(),lr=LR,weight_decay=.01)
def short():
    guard()
    seed=120;t=time.monotonic();log=[]
    for arm in 'CNM':
        data=Sources(arm);m,opt=build(seed,arm)
        start=time.monotonic();rs=rngs(seed)
        steps=[update(m,opt,data,seed,j,rs)for j in range(1,7)]
        log.append(dict(arm=arm,steps=steps,wall=time.monotonic()-start))
        print(arm,log[-1]['wall'],steps[-1]['loss'],steps[-1]['grad'],flush=True)
        del data,m,opt
    for i in range(6):
        for k in ('values','legacy'):assert len({x['steps'][i]['req'][k].tobytes()for x in log})==1
    save(BASE/'pilottrain.gz',dict(cost=time.monotonic()-t,records=log))
def traininglock():
    guard();pilot=read(BASE/'pilottrain.gz')
    codes=['net121','learn121','data121','labels121','panel121','time121','observe121','pay121','select121','design121','pool121']
    paths=[*(BASE/'tensors').rglob('*'),*(W/'rosters').glob('*.gz'),*(BASE/'labels').rglob('*.gz'),*(BASE/'panel').rglob('*.gz')]
    lock('training',scope=digest(W/'scope.json'),pilot=digest(BASE/'pilottrain.gz'),code={k:digest(E/(k+'.py'))for k in codes},
        sources={p.relative_to(W).as_posix():digest(p)for p in paths if p.is_file()},steps=STEPS,lr=LR,seeds=[120,121,122],
        parents={i:digest(F/f'models/KB_{i}_full/value.pt')for i in [120,121,122]},groups=f.check_split(),
        arch='Cross FP32 single AdamW step .01 decay, global clip 1. 64 old value, 8 shared old abilities, 16 stratified time or old, 8 pairs. P4 .45 * .04 in joint, .45 in diagnostic. No offline witness.',
        hold='Reversed D4 pair and joint reserve at D2 absent from training. Separate phases and forced records. No development early stop.',
        labels='All full-contract rows eligible(). Eight coupled conditional worlds per primary root. 24 replicate screen separate. No P4 adjustment to individual labels. Predeclared dose for all seeds.')
if __name__=='__main__':globals()[sys.argv[1]]()
