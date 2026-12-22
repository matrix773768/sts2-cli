"""Post-hoc transfer of a learned multiplicative factor through a declared listener topic."""
from card_fit import *
def public_graph():
    labels=[(0,0,1),(1,0,1),(2,1,2),(2,1,3)]
    return [(i+4,j+4)for i,u in enumerate(labels)for j,v in enumerate(labels)if i!=j and u[:2]==v[:2]]
def factors(expr):
    if type(expr)==int:return {}
    v={}
    if expr[0]==1 and len(expr)==3 and all(type(k)==int for k in expr[1:]):
        for a,b in ((expr[1],expr[2]),(expr[2],expr[1])):
            if a>=4 and b<4:v[a]=b
    for e in expr[1:]:v.update(factors(e))
    return v
def sub(t,old,val):
    if type(t)==int:return val if t==old else t
    return (t[0],*sorted([sub(w,old,val)for w in t[1:]],key=repr))
def propose(base,source,mode):
    if mode=='single':return base,0
    if mode=='wrong-topic':edges=[(4,6),(5,7),(6,4),(7,5)]
    else:edges=public_graph()
    src=factors(source)
    found=None
    for old,target in edges:
        if old not in src:continue
        key=src[old]
        if mode=='wrong-factor':key=(key+1)%4
        replace=(1,*sorted((key,target)))
        v=sub(base,target,replace)
        if v!=base and v in termset():found=v
    return (base,0)if found is None else(found,1)
@lru_cache(None)
def termset():return {w:i for i,(n,w)in enumerate(all_terms(8,5))}
def check_full(graph,x,y):
    # No held environment or card enters this observational-equivalence check.
    result=[]
    for k in range(4):
        ig=candidates(1,k,True);qg=candidates(1,k,False)
        pair=[]
        for e in [(0,2,5,6),(0,(1,3,6),2,5)]:
            formula=termset()[e];z=replay_card(x,1,formula,0)
            pair.append(z)
        u,v=pair
        xx=x[ig,:128]
        result.append(dict(fold=k,train_sides=int(u[ig,:128].size),active_untriggered=int(((xx[:,:,:,6]>0)&(xx[:,:,:,3]==0)).sum()),disagree=int((u[ig,:128]!=v[ig,:128]).sum()),wrong_short=int((u[ig,:128]!=y[ig,:128,:,1]).sum()),wrong_long=int((v[ig,:128]!=y[ig,:128,:,1]).sum()),query_delta=int((u[qg,128:]!=v[qg,128:]).sum())))
    table('coverage-gap',result)
def go():
    x,y=arrays();check_full(public_graph(),x,y)
    src=unpack(D/'cards/exhaustive.gz')
    fitted={(r['endpoint'],r['fold'],r['seed'],r['shots']):r for r in src if r['method']==('enum'if r['endpoint']==0 else 'gate')}
    data=[];checks=[]
    for seed in SEEDS4:
        keys,indices=orders(seed)
        for n in [1,4,16,64,128]:
            for h,(ep,k)in enumerate(keys):
                base=fitted[ep,k,seed,n];other=fitted[1-ep,k,seed,n]
                chosen=all_terms(8,5)[base['term']][1];donor=all_terms(8,5)[other['term']][1]
                g,i=indices[h,:n].T
                for mode in ('single','wrong-topic','wrong-factor','matched'):
                    replacement,offered=propose(chosen,donor,mode)
                    use=termset()[replacement];gate=base['gate']
                    if offered:
                        pred=replay_card(x[g,i,None,None,:].reshape(n,1,2,10),ep,use,gate)[:,0,:]
                        if np.sum(pred!=y[g,i,:,ep])>base['train_errors']:use=base['term']
                    z=replay_card(x,ep,use,gate)
                    for group in candidates(ep,k,False):
                        u=y[group,128:,:,ep]
                        b=(z[group,128:]==u).all(1)
                        different=u[:,0]!=u[:,1]
                        data.append(dict(mode=mode,seed=seed,fold=k,group=group,n=n,ep=ep,base=base['term'],source=other['term'],use=use,gate=gate,offered=offered,accepted=int(base['term']!=use),success=int(b.sum()),count=len(b),changed=int(different.sum()),changed_hit=int(b[different].sum())))
                        checks.append(b)
    put(D/'cards/share.gz',data)
    save_np(D/'cards/share.npz',hit=np.stack(checks))
    for n in (1,4,16,64,128):
        print(n,*[round(np.mean([a['success']/a['count'] for a in data if a['ep']==ep and a['mode']==mode and a['n']==n]),5)for ep in (1,0) for mode in ('single','wrong-topic','wrong-factor','matched')])
if __name__=='__main__':
    with job('card-share'):go()
