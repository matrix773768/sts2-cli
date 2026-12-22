"""One isolated copy per word, dose, training stage, method and seed. No query examples accepted."""
from common import *
from memory import adapt_memory,Controller
from factor import invert
from induce import *
from flat import *
import copy
def neural_adapt(base,support,style):
    net=copy.deepcopy(base)
    net.rnn.flatten_parameters()
    if not support:return net,dict(steps=0,presentations=0,labels=0)
    device=next(base.parameters()).device
    qset=[q[0] for q,s,c in support]
    assert len(set(qset))==1
    token=qset[0]
    if style=='role':
        # One unknown role, trained controller predicts its position(s).
        qs=[mask_roles(q) for q,s,c in support]
        if not net.keys:net.generate([support[0][0]],[2])
        sc=Flat.generate(net,qs,[2]*len(qs))
        votes=Counter()
        for z,(q,s,c)in zip(sc,support):
            z=tuple(i-1 if i>NUM else i if i<NUM else NUM+20 for i in z)
            if ROLE[0] in z:
                word=invert(c,z,ROLE[0])
                if word:votes[word]+=1
        if votes:net.keys[token]=votes.most_common(1)[0][0]
        return net,dict(steps=0,presentations=len(qs),labels=sum(len(c)for q,s,c in support))
    # Uniform over nested prefixes. Every positive dose divides 1024.
    assert style in ('joint','word','all','guard','mild')
    ids=np.random.default_rng(1933).permutation(np.arange(1024)%len(support)).reshape(64,16)
    mat=torch.as_tensor(ids,dtype=torch.long,device=device)
    text=inputs(support,device)
    labels=sum(len(c) for q,s,c in support)*(1024//len(support))
    if style in ('joint','word','guard','mild'):
        other=[p for p in net.parameters()if p is not net.entity.weight]
        for p in other:p.requires_grad_(style!='word')
        params=[dict(params=[net.entity.weight],lr=.08)]
        if style!='word':params.append(dict(params=other,lr={'joint':.00015,'guard':.00003,'mild':.000075}[style]))
        sel=torch.zeros_like(net.entity.weight)
        sel[token,:]=1
        hook=net.entity.weight.register_hook(lambda g:g*sel)
    else:params=[dict(params=net.parameters(),lr=.0003)]
    opt=torch.optim.AdamW(params,weight_decay=0.,fused=True)
    net.train()
    limit=max(len(c)for q,s,c in support)
    for i in range(64):
        a=mat[i]
        opt.zero_grad(set_to_none=True)
        loss=net(text[0][a],text[1][a],text[2][a,:limit])
        loss.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),1.);opt.step()
    if style!='all':hook.remove()
    return net.eval(),dict(steps=64,presentations=int(ids.size),labels=labels)
def derive(model,support,style):
    if style=='memory':
        return adapt_memory(model,support),dict(steps=0,presentations=len(support),labels=sum(len(c)for q,s,c in support))
    return neural_adapt(model,support,style)
def support_examples(v):
    # Training-only function, never imported into the execution VM.
    from lesson import expert
    return [(Question(*q),w[3],expert(Question(*q),w[3])) for q,w,y in v]
def dev_probe(model,style,stage,k,group,old,shots):
    rows=[(role,j,Question(*q),w,y)for role,data in group.items() if role!='support' for j,(q,w,y) in enumerate(data)]+old
    out=[]
    full=support_examples(group['support'])
    for n in shots:
        a=time.perf_counter()
        m,meter=derive(model,full[:n],style)
        dt=time.perf_counter()-a
        r=dev_score(m.generate,rows)
        v=r['summary']
        out.append(dict(style=style,stage=stage,k=k,n=n,adapt_s=dt,score_s=r['seconds'],new=np.mean([v[j] for j in ('solo','other','score','cover','later')]),**meter,**v))
    return out
def dev(style,tag,seed,short=False):
    from fit import loaded
    seed_all(seed)
    v=visible('development')
    x=pool_rows(v,4)
    old=[('old',i,q,w,y) for i,(name,j,q,w,y)in enumerate(x) if name.startswith('early')]
    out=[]
    for stage in ([12288] if short else [2048,12288]):
        if style=='memory':
            from memory import path_for
            model=js(path_for(tag,seed,stage))['model']
        else:model=loaded(tag,seed,stage)
        for k,group in v['adapt'].items():
            out+=dev_probe(model,style,stage,k,group,old,js('plan.json')['shots'])
        for n in js('plan.json')['shots']:
            subset=[a for a in out if a['n']==n and a['stage']==stage]
            print(style,stage,n,*[round(np.mean([a[j]for a in subset]),2)for j in ('new','old','adapt_s')])
    table('adapt-dev-%s-%d-%s'%(style,seed,'last'if short else 'both'),out)
if __name__=='__main__':
    with job('adapt-dev-'+sys.argv[1]):dev(sys.argv[1],sys.argv[2],int(sys.argv[3]),len(sys.argv)>4)
