"""Estimate return on additional native search from public state and the first 96 steps.
Only the donor-separated training subset is fitted. An integer lookup table avoids
online rounding ambiguity. Its scores control FIFO depth only, never a commitment.
"""
from nbase import *
from stopping_data import Z,RATES
import numpy as np
from ncp import csvtext
S=Z/'stopping'
def open_data():
    src=read(S/'labels.json')
    assert RATES==src['rates']
    data=[]
    for k,h in enumerate(src['shards']):
        p=S/f'{k}.gz';assert fh(p)==h
        data.extend(read(p))
    train=np.array([r[0]%7!=0 for r in data])
    obs=np.asarray([r[4]for r in data],dtype='i4')
    quality=np.asarray([r[5]for r in data],dtype='f8')
    paid=np.minimum(np.asarray([r[3]for r in data])[:,None],RATES)
    when=np.asarray([r[6:]for r in data])
    assert (np.diff(quality)>=0).all() and (paid>=96).all() and len(data)==sum(src['counts'][q] for q in ['fit','monitor'])
    return train,obs,quality,paid,when,data
def build(x,q,paid,seed,trees=48):
    rng=np.random.default_rng(seed)
    quality=q-q[:,0:1]
    work=paid-96.
    y=np.column_stack([quality,work/np.array(RATES)*.22])
    n=len(x)
    nodes=[];leaves=[]
    def fit(ids,depth):
        index=len(nodes);nodes.append(None)
        choice=None;best=0
        v=y[ids];target=v.sum(0)
        if depth and len(ids)>=112:
            features=rng.permutation(x.shape[1])[:9]
            for f in features:
                a=x[ids,f]
                # Random quantiles, fixed seed. Use per-observation improvement at all budgets.
                for t in np.unique(a[rng.integers(len(a),size=4)]):
                    left=a<=t;k=int(left.sum());l=len(ids)-k
                    if min(k,l)<50:continue
                    delta=v[left].sum(0)-target*(k/len(ids))
                    g=delta.dot(delta)*(len(ids)/(k*l))
                    if g>best:best=g;choice=(f,t,left)
        if choice is None:
            # Fixed-point expected quality gain and expected extra steps.
            a=np.rint(quality[ids].mean(0)*1_000_000).astype('i4')
            b=np.rint(work[ids].mean(0)*16).astype('i4')
            nodes[index]=[-1,len(leaves),0,0]
            leaves.append(np.r_[a,b].tolist())
        else:
            f,t,left=choice
            nodes[index]=[int(f),int(t),fit(ids[left],depth-1),fit(ids[~left],depth-1)]
        return index
    roots=[fit(rng.choice(n,int(n*.82),replace=False),6)for _ in range(trees)]
    return dict(roots=roots,nodes=nodes,leaves=leaves)
def predict(x,model):
    nodes=np.asarray(model['nodes'],'i4');leaves=np.asarray(model['leaves'],'i8')
    cursor=np.tile(model['roots'],(len(x),1))
    for _ in range(6):
        f,t,l,r=nodes[cursor].transpose(2,0,1)
        cursor=np.where(f>=0,np.where(x[np.arange(len(x))[:,None],f]<=t,l,r),cursor)
    assert (nodes[cursor,0]==-1).all()
    outputs=leaves[nodes[cursor,1]].sum(axis=1)
    return np.split(outputs,2,axis=1)
def assign(y,l,price,minimum=96,maximum=1024):
    idx=[i for i,a in enumerate(RATES)if minimum<=a<=maximum]
    return np.asarray(idx)[(16*y-price*l)[:,idx].argmax(axis=1)]
def export(model):
    def line(name,shape,data):
        return f'static {name}:[{shape};{len(data)}]={raw(data).decode()};\n'
    return line('RATES','i32',RATES)+line('ROOTS','i32',model['roots'])+line('NODES','[i32;4]',model['nodes'])+line('FC','[i32;28]',model['leaves'])
def curve(x,quality,paid,t,model):
    forecast,cost=predict(x,model)
    out=[];m=np.arange(len(x))
    def grade(mode,pen,idx):
        dose=np.asarray(RATES)[idx]
        row=dict(mode=mode,price=pen,roots=len(x),mean_dose=float(dose.mean()),q=int(np.sum(dose>192)),
                 cost=float(paid[m,idx].mean()),utility=float(quality[m,idx].mean()))
        for name,times in zip(['goal','near','kill'],t.T):
            ok=(times>0)&(dose>=times)
            row[name]=int(ok.sum());row[name+'_n']=int((times>0).sum())
            row[name+'_plus']=int((ok&(times>192)).sum())
            row[name+'_lost']=int(((~ok)&(times>0)&(times<=192)).sum())
        out.append(row)
    for j,h in enumerate(RATES):grade('FIFO',h,np.full(len(x),j))
    for floor in [96,192]:
        for price in [50,75,100,125,150,175,200,225,250,300,350,400,450,500,600,700,800,900,1100,1400,1800,2400,3600]:
            grade('adaptive'+str(floor),price,assign(forecast,cost,price,minimum=floor))
    return out
def run(label,seed):
    p=S/label
    assert label.isalnum()and not p.exists()
    train,x,q,c,t,r=open_data()
    h=put(p/'spec.json',dict(seed=int(seed),data=fh(S/'labels.json'),source=fh(Path(__file__)),
        purpose='forecast extra W target and near/kill coverage minus predicted steps; no direct HP or terminal choice',
        train=int(train.sum()),monitor=int((~train).sum()),train_donors=len({row[0]for row in r if row[0]%7}),
        monitor_donors=len({row[0]for row in r if not row[0]%7})))
    model=build(x[train],q[train],c[train],int(seed))
    monitor=~train
    rows=curve(x[monitor],q[monitor],c[monitor],t[monitor],model)
    py=put(p/'forest.gz',model);rust=put(p/'tree.rs',export(model));csv=put(p/'monitor.csv',csvtext(rows))
    put(p/'fit.json',dict(spec=h,forest=py,script=rust,monitor=csv,trees=len(model['roots']),nodes=len(model['nodes'])))
    for z in rows:
        if z['mode']=='FIFO'or 170<z['cost']<245:
            print(z['mode'],z['price'],round(z['cost'],1),z['goal'],z['goal_plus'],z['goal_lost'],z['near'],z['kill'])
if __name__=='__main__':run(*sys.argv[1:])
