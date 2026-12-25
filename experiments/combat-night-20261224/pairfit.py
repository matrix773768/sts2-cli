"""An experiment on the identical sealed fit partition.
Treat different frontiers within one root as competing alternatives.
No new trajectories, no fit on development, monitor or held-out rows.
"""
from student_fit import load,rust,forward_cpu,Z
from nbase import *
import numpy as np,math
def features(w,data,ids):
    return np.clip((data[ids,:64].astype('f4')-np.asarray(w['mu'],'f4'))*np.asarray(w['scale'],'f4'),-6,6)
def compare(w,x,m,teacher):
    """Capture of the post-prefix teacher branches. Real admission is tested separately."""
    watch=m[(m[:,5]==1)&(m[:,4]>0)]
    total=Counter();n=Counter()
    for rank,k,j,t,*rest in watch:
        # The four heads supply one priority, no test of future reachability.
        index=np.arange(j,j+t)
        y=forward_cpu(x[index,:64].astype('f4'),w)
        s=np.clip(y,-8,6)@np.array([.71,.21,.065,.015],'f4')
        label=x[index,65]
        for head in (96,192):
            ok=(x[index,64]>=head)
            ids=np.where(ok)[0]
            if not len(ids):continue
            for metric,score in (('new',s),('M0',teacher[index])):
                order=ids[np.argsort(-score[ids],kind='stable')]
                for prefix,b in (('goal',1),('near',2),('kill',4)):
                    eligible=(label&b)>0
                    num=int(eligible[ids].sum())
                    if not num:continue
                    key=f'{metric}-{prefix}-{head}'
                    n[key]+=1
                    for pct in (10,25):
                        take=order[:max(1,len(ids)*pct//100)]
                        found=int(eligible[take].sum())
                        total[key+'-'+str(pct)]+=found/num
                        total[key+'-'+str(pct)+'a']+=int(found==num)
    metrics={k:v/n[k.rsplit('-',1)[0]]for k,v in total.items()}
    overall={}
    for who in ('new','M0'):
        overall[who]=sum(a*metrics[f'{who}-{name}-{head}-{p}'] for name,a in (('goal',3),('near',1),('kill',.4))
                        for head in (96,192)for p in ('10','25','25a'))/26.4
    return dict(metrics=metrics,score=overall,rows=n)
def restore():
    v=Z/'models/M0';h=read(v/'curve.json');f=v/f"e{h['chosen']:02d}.gz"
    assert fh(f)==h['history'][h['chosen']]['weights']
    parent=read(f)
    x,m,proof=load(['t0','t1'])
    assert proof==read(v/'args.json')['inputs']
    pred=np.empty(len(x),'f4')
    for i in range(0,len(x),32768):
        a=np.clip(forward_cpu(x[i:i+32768,:64].astype('f4'),parent),-8,6)
        pred[i:i+32768]=a@np.array([.87,.11,.02,0],'f4')
    return parent,fh(f),x,m,pred,proof
def choices(x,m,pred):
    targets=[]
    for rank,k,j,t,heavy,mon,*rest in m:
        if mon or not heavy:continue
        assert rank%7
        for head in (0,96,192):
            ids=np.arange(j,j+t,dtype='i4')
            ids=ids[x[ids,64]>=head]
            for q,b in enumerate([1,2,4,8]):
                pos=x[ids,65]&b>0
                if not pos.any() or pos.all():continue
                neg=ids[~pos]
                high=neg[np.argsort(-pred[neg],kind='stable')[:max(4,len(neg)//6)]]
                targets.append((ids[pos],neg,high,q,head))
    assert targets
    return targets
def run(tag='M1',epochs='15',seed='24122503'):
    import torch
    start=clock();checktime(7200);guard(2e9)
    torch.set_num_threads(2);torch.set_num_interop_threads(1)
    torch.manual_seed(int(seed));rng=np.random.default_rng(int(seed))
    old,prev,x,m,pred,inputs=restore()
    pool=choices(x,m,pred);p=Z/'models'/tag;assert not p.exists()
    groups=Counter(f'{col}:{head}'for pos,neg,high,col,head in pool)
    get=put(p/'args.json',dict(parent=prev,inputs=inputs,warm_start=True,public=fh(H/'sibling.rs'),
        train=fh(Path(__file__)),participant='only teacher roots above 192 transitions, fit fold',
        size=len(pool),groups=groups,seed=seed,epochs=epochs,torch=torch.__version__,device='cpu',
        loss='same-root softplus(negative - positive), 50% negative samples among top-1/6 under prior model, logit anchor to initial head',
        select='mean branch capture @10%, @25%, and route complete @25% in teacher tail after 96 and 192 on monitoring donors. weights 3,1,.4'))
    model=torch.nn.Sequential(torch.nn.Linear(64,24),torch.nn.ReLU(),torch.nn.Linear(24,4))
    for t,key in zip(model.parameters(),['w1','b1','w2','b2']):t.data.copy_(torch.as_tensor(old[key]))
    import copy
    anchor=copy.deepcopy(model).eval()
    opt=torch.optim.AdamW(model.parameters(),lr=.002,weight_decay=.0001)
    def snap():
        return {k:old[k]for k in ('mu','scale')}|{k:v.detach().numpy().tolist()for k,v in zip(['w1','b1','w2','b2'],model.parameters())}
    assert snap()==old
    logs=[];num=int(epochs);steps=0
    for epoch in range(num+1):
        checktime(4800)
        loss=0.
        if epoch:
            size=len(pool)
            draw=rng.random((3,size,8));array=np.empty((size,8,3),'i4')
            for i,(pos,neg,high,q,head)in enumerate(pool):
                idx=draw[:,i,:]
                array[i,:,0]=pos[(idx[0]*len(pos)).astype('i4')]
                array[i,:,1]=neg[(idx[1]*len(neg)).astype('i4')]
                array[i,:4,1]=high[(idx[2,:4]*len(high)).astype('i4')]
                array[i,:,2]=q
            shuffled=rng.permutation(array.reshape(-1,3),axis=0)
            opt.param_groups[0]['lr']=.00012+.00095*(1+math.cos(math.pi*(epoch-1)/(num-1)))
            for i in range(0,len(shuffled),2048):
                a=shuffled[i:i+2048];ids=a[:,:2].ravel();ch=torch.as_tensor(a[:,2].astype('i8'))
                coeff=torch.tensor([2.4,1.,1.,.25])[ch]
                state=torch.from_numpy(features(old,x,ids))
                out=model(state)
                with torch.no_grad():org=anchor(state)
                off=out.gather(1,ch.repeat_interleave(2).view(-1,1)).reshape(-1,2)
                pair=(torch.nn.functional.softplus(.45+off[:,1]-off[:,0])*coeff).mean()
                criterion=pair+.009*((out-org)**2).mean()
                opt.zero_grad(set_to_none=True);criterion.backward();opt.step();steps+=1
                loss+=float(criterion)*len(a)/len(shuffled)
        w=snap();metrics=compare(w,x,m,pred);quality=metrics['score']['new']
        h=put(p/f'e{epoch:02d}.gz',w)
        logs.append(dict(epoch=epoch,steps=steps,loss=loss,metrics=metrics,quality=quality,weights=h,time=clock()-start))
        print(now(),tag,epoch,steps,round(quality,5),flush=True)
    chosen=max(range(len(logs)),key=lambda j:logs[j]['quality'])
    f=p/f'e{chosen:02d}.gz';q=read(f);assert fh(f)==logs[chosen]['weights']
    head=put(p/'student.rs',rust(q))
    put(p/'curve.json',dict(head=head,args=get,history=logs,chosen=chosen,elapsed=clock()-start))
    print('selected',chosen,logs[chosen]['metrics']['score'],head)
def check():
    old,prev,x,m,pred,inputs=restore()
    p=Z/'models/M1';c=read(p/'curve.json');params=read(p/'args.json')
    assert c['args']==fh(p/'args.json') and params['parent']==prev and params['inputs']==inputs
    chosen=max(c['history'],key=lambda a:a['quality'])
    assert chosen['epoch']==c['chosen']
    f=p/f"e{c['chosen']:02d}.gz"
    assert chosen['weights']==fh(f) and rust(read(f)).encode()==(p/'student.rs').read_bytes()
    assert fh(p/'student.rs')==c['head'] and compare(read(f),x,m,pred)==chosen['metrics']
    print('PASS',c['chosen'],c['head'])
if __name__=='__main__':check()
