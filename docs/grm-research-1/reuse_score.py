"""Evaluate a complete receipt only. Merge supplemental predictions strictly from selected support matches."""
from reuse_design import *
from integer_check import truth_all,execute
METHODS=SOLVERS+COMBINED+['hindsight']
CONTRAST=[('soft','equal'),('soft','prior'),('soft','old4'),('soft','new4'),('soft','old9'),('soft','new9'),('soft','slow9'),('soft','hard'),('rescue','old4'),('rescue','old9'),('shortest','old9'),('new4','old4'),('slow4','old4'),('slow4','new4'),('new9','old9'),('slow9','old9'),('hindsight','soft')]
def load_data():
    cfg=check()
    assert fh(U/'layout.json')==cfg['index']and fh(U/'scoring.npz')==cfg['answers']
    receipt=js(U/'predicted.json');assert receipt['lock']==fh('reuse-lock.json')
    assert list(map(int,receipt['completed']))==list(f.IDS[:len(receipt['completed'])])
    rows=js(U/'layout.json');d=get_np(U/'scoring.npz')
    truth_all((rows,[w[:c[0]]for c,w in zip(rows,d['pos'])],d['x'],d['y']))
    assert len(rows)==cfg['count']
    return rows,d['x'],d['y'],receipt
def units(rows):
    buckets=defaultdict(lambda:defaultdict(list))
    for i,(k,t,j,u)in enumerate(rows):buckets[t][j].append(i)
    return {t:(sorted(v),np.array([v[j]for j in sorted(v)]))for t,v in buckets.items()}
def evaluate():
    rows,x,y,receipt=load_data();g=units(rows)
    holds=defaultdict(list);summs=[];by=[];compute=[]
    for word,h in receipt['completed'].items():
        z=U/word
        assert fh(z/'sent.json')==h
        m=js(z/'sent.json')
        assert m['plan']==fh('reuse-lock.json') and m['gate']==fh(z/'tuned.json')
        info=js(z/'tuned.json')
        assert info['parameters']==fh(z/'router.npz')
        choices={};selected={};fits={};leaves={};router={}
        for key in SOLVERS:
            rec=z/(key+'.json');assert fh(rec)==m['pred'][key]
            cost=js(rec);p=rec.with_suffix('.npz')
            assert fh(p)==cost['digest']
            ans=get_np(p)
            val,used=execute(ans['path'],x,True)
            ok=val==y;fits[key]=ok[:,:16].all(1);leaves[key]=np.array(list(map(len,used)))
            assert np.array_equal(fits[key],ans['fit'])
            choices[key]=ans['path'];selected[key]=ok[:,16:].all(1)
            router[key]=ans['gate']
            compute.append(dict(seed=word,choice=key,slots=cost['slots'],passes=cost['model_passes'],seconds=cost['seconds'],n=len(val),valid=ans['options'].sum(),peak=cost['mem']))
        # Switch on fit and description length only. No access to query arrays in primary routing.
        select0=fits['new4']&~fits['old4']
        mix={'rescue':select0,'shortest':select0|(fits['new4']&fits['old4']&(leaves['new4']<leaves['old4']))}
        for method,s in mix.items():
            picked=np.where(s[:,None],choices['new4'],choices['old4'])
            res=execute(picked,x,True)[0]
            selected[method]=(res[:,16:]==y[:,16:]).all(1)
            fits[method]=(res[:,:16]==y[:,:16]).all(1)
            router[method]=s.astype(np.float64)
        selected['hindsight']=selected['old4']|selected['new4']
        fits['hindsight']=fits['old4']|fits['new4']
        for rule in METHODS:
            vector=selected[rule];holds[rule].append(vector)
            for label,(groups,ix)in g.items():
                n=ix.size;right=vector[ix]
                weight=router.get(rule)
                mean=float(weight[ix].mean())if weight is not None and len(weight)else ''
                term=dict(seed=word,name=rule,topic=label)
                summs.append(dict(**term,n=n,correct=right.sum(),support=fits[rule][ix].sum(),avg_initial_weight=mean))
                by.extend([dict(**term,form=form,n=len(v),correct=v.sum())for form,v in zip(groups,right)])
    keep={k:np.stack(v).astype(int)for k,v in holds.items()}
    steps=[];drop=[];trans=[]
    for a,b in CONTRAST:
        rng=np.random.default_rng(774916)
        delta=keep[a]-keep[b]
        def agg(x):return np.mean([x[:,g[h][1]].mean((1,2))for h in PUBLIC],0)
        v=agg(delta);d=delta.mean(0)
        boot=[];world=[]
        for name in PUBLIC:
            groups,ii=g[name]
            vals=d[ii]
            k=len(groups)
            boot.append(vals.mean(1)[rng.integers(k,size=(5000,k))].mean(1))
            world.append(vals[np.arange(k)[None,:,None],rng.integers(16,size=(5000,k,16))].mean((1,2)))
            for j,form in enumerate(groups):
                ex=v.mean()+(np.delete(vals,j,0).mean()-vals.mean())/len(PUBLIC)
                drop.append(dict(first=a,second=b,group=name,form=form,delta=ex))
        t0,t1=np.quantile(np.mean(boot,0),[.025,.975])
        w0,w1=np.quantile(np.mean(world,0),[.025,.975])
        steps.append(dict(first=a,second=b,seeds=len(v),a=agg(keep[a]).mean(),b=agg(keep[b]).mean(),net=v.mean(),positive=(v>0).sum(),lowest=v.min(),highest=v.max(),class_low=t0,class_high=t1,world_low=w0,world_high=w1))
        for name,(_,i) in g.items():
            for s,word in enumerate(receipt['completed']):
                x0=keep[a][s,i];y0=keep[b][s,i]
                trans.append(dict(first=a,second=b,seed=word,group=name,total=i.size,gained=(x0>y0).sum(),lost=(x0<y0).sum(),kept=(x0&y0).sum(),neither=((x0+y0)==0).sum()))
    links={k:table('reuse-'+k,r)for k,r in [('summary',summs),('structure',by),('cost',compute),('pairs',steps),('omit',drop),('transition',trans)]}
    print(put('reuse-account.json',dict(pred=fh(U/'predicted.json'),report=links,at=now())))
    print([(z['first'],z['second'],round(z['net'],4))for z in steps])
if __name__=='__main__':
    with job('reuse-score'):evaluate()
