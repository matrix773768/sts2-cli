"""Synthetic property learning from four-row final aggregates only. No atomic support in the estimator."""
from guide import *
from numeric_search import search,decode,interp
from family_check import strict
def fold(z,ops):
    cells=z.unflatten(-1,(-1,4))
    op=ops[:,None]
    mx=cells.amax(-1);mn=cells.amin(-1)
    return torch.where(op==0,mx,torch.where(op==1,mn,torch.where(op==2,cells.sum(-1,dtype=torch.int32),mx-mn)))
def readout(y,op):
    u=y.reshape(len(y),-1,4)
    return np.choose(op,(u.max(-1),u.min(-1),u.sum(-1),np.ptp(u,axis=-1))).astype(np.int32)
def aggregated_cases(seed,per=8,level=16,wide=False):
    assert fh('tables/number-equivalence.csv')==js('families.json')['table']
    book=strict();r=np.random.default_rng(seed)
    c=[];indices=[]
    for k in (3,4,5,6):
        for tag in (['source','transfer'] if k<=4 else ['deep']):
            names=[j for j,g in choose(k,tag) if k==6 or (book[k,j][0]==j and (k<5 or not book[k,j][1]))]
            if len(names)>level:names=sorted(r.choice(names,level,False).tolist())
            for j in names:
                for m in range(per):
                    c.append((k,tag,j,m));indices.append(r.permutation(8)[:k].tolist())
    # 64 candidate worlds x 4 rows; 128 new query rows
    x=r.integers(0,8,(len(c),8,384),dtype=np.int32)
    if wide:x[:,:,256:]=r.integers(0,15,(len(c),8,128),dtype=np.int32)
    ops=r.integers(0,3,(len(c),64),dtype=np.int64)
    y=np.stack([exact(forms(k)[j],pos,u)for (k,_,j,_),pos,u in zip(c,indices,x)])
    return c,indices,x,y,ops
class FoldGuide(Guide):
    def __init__(self,kind='packed'):
        super().__init__('profile' if kind in ('packed','rich','transfer')else kind)
        self.flavor=kind
        if kind=='rich':self.per[0]=nn.Linear(20,64)
    def forward(self,x,y,mask,ops):
        values,valid=candidate_values(x,self.i,self.j,mask)
        partial=fold(values,ops)
        a=partial.float();b=y[:,None].float().expand_as(a)
        fit=(a==b).float().mean(-1)
        dist=(a.log1p()-b.log1p()).abs()
        closeness=fit-0.01*dist.mean(-1)
        if self.flavor=='match':g=closeness*5
        elif self.flavor=='correlation':g=4.*score_corr(a,b)+fit
        else:
            pool=fold(x,ops).float().log1p()
            p=pool[:,self.which[:,0]];q=pool[:,self.which[:,1]]
            rem=(b.remainder(a.clamp_min(1))==0)&(a>0)&(b>0)
            data=[a.log1p(),b.log1p(),p,q,dist,(a-b).abs().log1p(),(a==b).float(),(a<b).float(),(a==0).float(),(b==0).float(),rem.float(),(a==1).float()]
            if self.flavor=='rich':
                z=values.unflatten(-1,(-1,4))
                mx=z.amax(-1);mn=z.amin(-1)
                data.extend([mx.float().log1p(),mn.float().log1p(),(mx-mn).float().log1p(),(z==0).float().mean(-1)])
                data.extend([(ops[:,None]==j).float().expand_as(a)for j in range(4)])
            h=self.per(torch.stack(data,-1))
            vec=torch.cat((h.mean(2),h.amax(2),self.emb(self.typ)[None].expand(len(x),-1,-1)),dim=-1)
            v=self.local(vec)
            summary=v.masked_fill(~valid[:,:,None],-10000).amax(1,keepdim=True)
            g=self.final(torch.cat((v,summary.expand_as(v)),dim=-1)).squeeze(-1)
        return g.masked_fill(~valid,-1e8),values,closeness.masked_fill(~valid,-1e8)
def batch_agg(r,b,n,device):
    x,y,m,t=draw_states(r,training_bank_cached(),b,n*4,4)
    ops=r.integers(0,3,(b,n),dtype=np.int64)
    labels=readout(y,ops)
    return tuple(torch.as_tensor(a,device=device)for a in (x,labels,m,ops,t))
@lru_cache(None)
def training_bank_cached():return training_bank()
def optimize(net,opt,data):
    opt.zero_grad(set_to_none=True)
    score=net(*data[:-1])[0]
    loss=F.cross_entropy(score,data[-1])
    loss.backward()
    torch.nn.utils.clip_grad_norm_(net.parameters(),1.)
    opt.step()
    return torch.stack((loss.detach(),(score.argmax(1)==data[-1]).float().mean()))
class Adapter:
    def __init__(self,net,ops):self.net=net;self.ops=ops
    def __call__(self,x,y,mask):
        return self.net(x,y,mask,self.ops.repeat_interleave(len(x)//len(self.ops),0))
def infer(net,x,y,ops,width=4,device='cuda',memory=4000):
    b=max(1,min(len(x),memory//(width*y.shape[1])))
    parts=[]
    assert x.shape[2]==y.shape[1]*4 and y.shape==ops.shape
    for j in range(0,len(x),b):
        batch=[torch.as_tensor(a[j:j+b],device=device)for a in (x,y,ops)]
        ctl=Adapter(net,batch[2])
        parts.append([u.cpu().numpy()for u in search(ctl,batch[0],batch[1],width,5)])
    return tuple(np.concatenate(z,0)for z in zip(*parts))
def correctness(data,observed,readings,ops,actions,hit):
    c,pos,x,y,_=data
    program=[decode(z)for z in actions]
    support=np.stack([interp(e,w)for e,w in zip(program,observed)])
    trial=readout(support,ops)
    assert ((trial==readings).all(1)==(hit>0)).all()
    preds=np.stack([interp(e,w[:,256:])for e,w in zip(program,x)])
    exact=preds==y[:,256:];errors=np.abs(preds-y[:,256:])
    groups=np.broadcast_to(np.arange(4).repeat(8),(len(preds),32))
    agg=readout(preds,groups)==readout(y[:,256:],groups)
    return dict(actions=actions,hit=hit,query_ok=exact.all(1),num=exact.sum(1),mae=errors.mean(1),post=agg.sum(1),aggregate_ok=agg.all(1),novel_op=agg[:,24:].all(1))
def pilot():
    seed_all(65179)
    r=np.random.default_rng(65179)
    # Four repeated rows under max must reduce exactly to the transfer guide.
    net=FoldGuide('transfer').cuda().eval()
    old=Guide('profile').cuda().eval();old.load_state_dict(net.state_dict())
    x,y,m,_,_=batch_agg(r,24,16,'cuda')
    op=torch.zeros((len(x),16),device='cuda',dtype=torch.long)
    assert torch.equal(old(x[:,:,:16],y,m)[0],net(x[:,:,:16].repeat_interleave(4,-1),y,m,op)[0])
    assert torch.equal(fold(x,op),x.unflatten(-1,(16,4)).amax(-1))
    notes=[]
    for tag,b,n in [('packed',96,16),('rich',96,16),('rich',96,32)]:
        net=FoldGuide(tag).cuda()
        opt=torch.optim.AdamW(net.parameters(),lr=.001,fused=True)
        torch.cuda.reset_peak_memory_stats()
        for j in range(12):optimize(net,opt,batch_agg(r,b,n,'cuda'))
        torch.cuda.synchronize()
        s=time.perf_counter()
        loss,acc=torch.stack([optimize(net,opt,batch_agg(r,b,n,'cuda'))for j in range(120)]).mean(0).tolist()
        rec=dict(tag=tag,b=b,n=n,loss=loss,acc=acc,peak=torch.cuda.max_memory_allocated(),rate=120/(time.perf_counter()-s))
        print(rec,flush=True);notes.append(rec)
    put('aggregate-pilot.json',notes)
    data=aggregated_cases(986512,2,4)
    c,pos,x,y,ops=data
    for method in ('rich','correlation'):
        model=FoldGuide(method).cuda()
        label=readout(y[:,:64],ops[:,:16])
        action,hit,_=infer(model,x[:,:,:64],label,ops[:,:16])
        z=correctness(data,x[:,:,:64],label,ops[:,:16],action,hit)
        print('inference',method,len(c),sum(z['query_ok']))
if __name__=='__main__':
    with job('aggregate-pilot'):pilot()
