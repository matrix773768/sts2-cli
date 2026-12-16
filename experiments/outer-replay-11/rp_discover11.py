"""Single-input discovery. No dependency on other folds, completeness or reference choices."""
from rp_pack11 import *
from rules11 import select,number,flips,factors,PATH,lottery,by_path
from tree10 import route
import numpy as np
from itertools import groupby

def arrays(doc):
    # Real prefix subpanels have their own receipts. Never pad with skipped leaves.
    out={}
    for t in doc['blocks']:
        if not t['audit']['ok']:continue
        i,e,h=t['key']
        assert h in (2,3)
        n=t['shards'][0]['task']['n']
        a=np.full((n,64 if h==3 else 20,2),np.nan)
        for c in t['shards']:
            task=c['task']
            assert task['root']==i and task['enemy']==e and task['n']==n
            for r in c['rows']:
                p=task['moves'][r['a']]
                assert (len(p)==3)==(h==3) and r['h']=='N'
                j=number(p) if h==3 else p[0] if len(p)==1 else 4+4*p[0]+p[1]
                assert np.isnan(a[r['k'],j,0]) and r['net']==r['start']-r['end']
                a[r['k'],j]=r['net'],int(not r['won'])
        assert np.isfinite(a).all() and (i,e,h) not in out
        out[i,e,h]=a
    return out
def greedy(x,prefix):
    scores=dict(zip(TREE,np.r_[prefix.mean(0),x.mean(0)],strict=True))
    point,trace=route(scores,1)
    mass=route(scores,1,share=True)[0]
    dist=[0.]*64
    for p,v in mass.items():dist[number(p)]=v
    return dict(index=[number(next(iter(point)))],ties=[len(mass)],split=dist,trace=trace)
def discover(matrix,allocation):
    decisions=[];candidates=[];label=[]
    for i,items in groupby(allocation,key=lambda v:v['id']):
        elite,boss=items
        seed=elite['seed']
        assert [elite['tier'],boss['tier']]==['ELITE','BOSS']
        assert lottery(seed)==(elite['square'],elite['pair'])==(boss['square'],boss['pair'])
        for name,qs in [('elite',[elite]),('boss',[boss]),('shared',[elite,boss])]:
            if not all((i,t['enemy'],3) in matrix for t in qs):continue
            x=np.mean([matrix[i,t['enemy'],3][:,:,0] for t in qs],axis=0)
            assert x.shape==(8,64)
            picks=select(x,seed)
            if all((i,t['enemy'],2) in matrix for t in qs):
                pre=np.mean([matrix[i,t['enemy'],2][:,:,0] for t in qs],axis=0)
                picks['G8']=greedy(x,pre)
            decisions.append(dict(id=i,seed=seed,scope=name,square=elite['square'],pair=elite['pair'],picks=picks))
            if len(qs)==2:continue
            enemy=qs[0]['enemy']
            f=x.mean(0)
            q,add,res=factors(f)
            assert np.allclose(q.sum(1),0)
            label.append(dict(id=i,seed=seed,enemy=enemy,mu=float(f.mean()),q=q.tolist(),F=f.tolist(),
                              additive=add.tolist(),residual=res.tolist()))
            for (u,a,v,b),g,h in flips(f):
                if g*h<0:
                    candidates.append(dict(id=i,seed=seed,enemy=enemy,i=u,a=a,j=v,b=b,
                        alone=g,together=h,score=min(abs(g),abs(h))))
    order=sorted(candidates,key=lambda t:(-t['score'],t['seed'],t['i'],t['a'],t['j'],t['b'],t['enemy']))
    top={}
    for t in order:
        top.setdefault(t['seed'],t)
        if len(top)==5:break
    return dict(decisions=decisions,labels=label,flip_count=len(candidates),top=list(top.values()))
def one_fold(g):
    assert g in ('A','B')
    d=observe(g)
    assert d['g']==g
    return dict(fold=g,evidence=sha(R/f'observations-{g}.json.gz'),lock=sha(R/'held.json.gz'),
        **discover(arrays(d),setup('held')['lock']['prediction']['allocation']))
def decision(g):return frozen(f'choose-{g}.json.gz')
if __name__=='__main__':
    gc.disable()
    gate(240000000,False)
    g=sys.argv[1]
    assert g in ('A','B')
    publish_phase(g)
    item=one_fold(g)
    put(f'choose-{g}.json.gz',item)
    print(g,len(item['decisions']),len(item['labels']),len(item['top']),sha(R/f'choose-{g}.json.gz'),flush=True)
