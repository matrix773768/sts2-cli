"""Separate post-reveal existence, proposed first moves and realized 4-attempt routes."""
from fit11 import Data, Witness
from data11 import answers,files
from moments11 import summary
from net11 import *
from lab11 import *
from measure11 import balanced
def trained():
    out=[]
    for p in sorted((H/'models').glob('*.json')):
        r=read(p);m=r['metrics']
        out.append(dict(key=r['key'],seed=r['seed'],width=r['arch']['w'],params=r['params'],nonlex=r['nonlex'],n=r['n'],
          pre=r['pre']if r['arm'] in ('KA','KB','Kpre')else 0,steps=r['steps'],checkpoint=r['chosen'],seconds=r['seconds'],
          plan=m['plan'],mae=m['mae'],pair=m['pair'],bias=m['mean'],brier=m['brier'],joint=m['joint'],p2=m['p2'],moment=m['m1'],
          top1=m['top'][0]if r['arm']=='KB'else '',top4=m['top'][1]if r['arm']=='KB'else '',sha=r['sha']))
    table('LEARNING',out)
def pool(rows,key):
    x=defaultdict(list)
    for r in rows:x[key(r)].append(r)
    return x.values()
def grouped(rows,cols):
    for fields in [['state','id','donor'],['id','donor'],['donor']]:
        rows=[dict(**{k:g[0][k]for k in fields},**{k:st.fmean(q[k] for q in g)for k in cols}) for g in pool(rows,lambda x:tuple(x[k]for k in fields))]
    return summary(rows,cols)
def edge(v,rank,iq):
    # Plan a fixed 2 x 2: for each of two first actions, try that play then child index zero.
    # Non-PlayCard, missing or inadmissible stop consumes the slot. No answer used in proposal.
    legal=[i for i,k in enumerate(v['d']['menu']) if i!=v['d']['mask']and k.startswith('PlayCard')]
    work=[x for k in rank[:2] for x in [(legal[k],),(legal[k],0)]]
    d,b,e=questions(v['c'])[iq]
    ok={tuple(path)for path,a,c,t,*_ in v['paths'] if a>=d and c>=b and t>=e}
    return int(any(w in ok for w in work))
@torch.inference_mode()
def run():
    trained();torch.set_num_threads(1);d=Data('dev','main');a=d.cols
    train=np.load(W/'tensors/main/train_F.npy');ref=train[train[:,0,3]>0,:,0].mean(0)
    w=Witness(32);w.load_state_dict(torch.load(H/'models/main_KB_110.offline',weights_only=True));w.eval()
    def infer(arm):
        m=load(read(H/f'models/main_{arm}_110.json'))
        result=[];votes=[]
        for k in torch.arange(d.n).split(96):
            _,_,f,s,_,_=d.knowledge(m,w,k)
            c,z=f.chunk(2);result.append(torch.stack([c,z],1));votes.append(s)
        c,z=torch.cat(result).numpy().transpose(1,0,2,3);return c,z,torch.cat(votes).numpy()
    cb,db,score=infer('KB');ca,da,_=infer('KA')
    f=a['F'].numpy();labels=a['good'].numpy();info=a['info'].numpy()
    j=0;allrows=[];wrows=[];examples=[];tot=Counter();hist=defaultdict(list)
    for name,p in files('dev','main'):
        z=read(p)
        for row in z['rows']:
            for ic,t in enumerate(row['cuts']):
                i=j;j+=1
                valid=bool(f[i,0,-1])
                assert d.meta[i][1]==z['id']and int(d.meta[i][-2])==ic and np.allclose(answers(t)[0],f[i])
                tot['seen']+=1
                if not valid:
                    tot['unknown']+=1
                    if t['n'][3] and not any(e['tag']=='capped'for e in examples):examples.append(dict(tag='capped',id=z['id'],i=i,t=t))
                    continue
                ident=dict(id=z['id'],state=d.meta[i][-1],donor=z['donor'],source=name)
                y=f[i,:,0];pred=cb[i,:,0];post=db[i,:,0];fixed=ca[i,:,0]
                b1=(pred-y)**2;b2=(fixed-y)**2;b0=(ref-y)**2
                falsePos=((post>=.5)&(y==0)).sum();falseNeg=((post<.5)&(y==1)).sum()
                # moments are E[I B], E[I B^2]. Condition only where denominator is stable.
                allrows.append(dict(**ident,idx=i,primary=float(b1[0]),ka=float(b2[0]),prior=float(b0[0]),
                    improvement=float(b0[0]-b1[0]),overKA=float(b2[0]-b1[0]),truth=float(y[0]),pred=float(pred[0]),
                    group=float(b1.mean()),p2=float(((post>=.5)==y).mean()),fp=int(falsePos),fn=int(falseNeg),
                    m1=float(abs(cb[i,:,1]-f[i,:,1]).mean()*15),m2=float(abs(cb[i,:,2]-f[i,:,2]).mean()*225),
                    mono=float((pred[1:4]>pred[0]+1e-6).mean()),magnitude=float(np.maximum(pred[1:4]-pred[0],0).mean())))
                for q in range(7):
                    if pred[q]>=.15 and y[q]:hist['cond'].append(abs(cb[i,q,1]/pred[q]-f[i,q,1])*15)
                    if y[q]:tot['positive']+=1
                    g=labels[i,q];L=np.flatnonzero(g)
                    if not (g.max()>0 and g.min()<0):continue
                    ix=L[np.argsort(-score[i,q,L],kind='stable')]
                    wrows.append(dict(**ident,idx=i,q=q,n=len(L),good=int(sum(g>0)),W1=int(g[ix[0]]>0),W4=int(any(g[ix[:4]]>0)),
                        base1=int(g[L[0]]>0),base4=int(any(g[L[:4]]>0)),route=edge(t,ix,q),baseRoute=edge(t,L,q)))
                    tag='multi' if len(set(ix[g[ix]>0]))>1 else 'miss' if g[ix[0]]<0 else None
                    if tag and not any(e['tag']==tag for e in examples):examples.append(dict(tag=tag,id=z['id'],i=i,t=t,q=q,rank=ix.tolist()))
    assert j==d.n
    for i,k in d.pairs:
        if f[i,0,3]and f[k,0,3]:
            hist['p4'].append(abs((cb[i,:6,0]-cb[k,:6,0])-(f[i,:6,0]-f[k,:6,0])).mean())
            hist['p4zero'].append(abs(f[i,:6,0]-f[k,:6,0]).mean())
    store(W/'proof/examples.gz',examples);store(W/'proof/dev.gz',dict(C=allrows,W=wrows))
    wkeys=['W1','W4','base1','base4','route','baseRoute']
    metrics='primary ka prior improvement overKA truth pred group p2 fp fn m1 m2 mono magnitude'.split()
    tab=[]
    for source in ['all','N','T','G']:
        part=[r for r in allrows if source=='all'or r['source']==source]
        for line in grouped(part,metrics):tab.append(dict(source=source,steps=len(part),**line))
    table('KNOWLEDGE',tab);table('WITNESS',grouped(wrows,wkeys))
    bins=[]
    for part in np.array_split(sorted(allrows,key=lambda r:r['pred']),8):
        bins.append(dict(n=len(part),p=np.mean([x['pred']for x in part]),rate=np.mean([x['truth']for x in part])))
    table('P3_BINS',bins)
    out=dict(counts=tot,w=len(wrows),other={k:[len(v),float(np.mean(v))] for k,v in hist.items()})
    log(H/'knowledge.json',out);print(out)
if __name__=='__main__':run()
