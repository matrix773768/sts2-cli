"""Read the precommitted accelerated-Width trigger. Count the full price for every position,
including ineligible ones; do not infer the missing P or W follow-through or scale to whole battles."""
from nbase import *
import numpy as np
from ncp import csvtext
from statistics import fmean
import wide_gate as gate
def measure(X,root,weights,seed=251235):
    # Add contributions inside each real donor and stratum before bootstrap.
    worlds=sorted({x['master']for x in root});ix={u:i for i,u in enumerate(worlds)}
    cells=sorted({x['cell']for x in root});assert len(cells)==8
    s={name:i for i,name in enumerate(cells)}
    a=np.zeros((len(worlds),8,X.shape[1]+1))
    for features,meta in zip(X,root,strict=True):
        a[ix[meta['master']],s[meta['cell']]]+=np.r_[1.,features]
    def aggregate(t):
        x=(t[...,1:]/t[...,:1]).mean(-2)
        return np.c_[x,x[:,0]/x[:,1]]
    point=aggregate(a.sum(0)[None])[0]
    samples=[];rng=np.random.default_rng(seed)
    for _ in range(32):
        k=len(ix);idx=rng.integers(k,size=(128,k))
        z=np.bincount((idx+np.arange(128)[:,None]*k).ravel(),minlength=k*128).reshape((128,k))
        g=(z@a.reshape(len(a),-1)).reshape((128,*a.shape[1:]))
        assert np.all(g[:,:,0])
        samples.extend(aggregate(g))
    lo,hi=np.quantile(samples,[.025,.975],axis=0)
    return {k+tail:float(col[i])for i,k in enumerate(weights+['ratio'])for tail,col in [('',point),('_low',lo),('_high',hi)]}
def reselect(item,menu,limit):
    a=time.perf_counter_ns()
    sid=sig(['night/D2/public/v1',item['row']['cell'],item['row']['enc'],item['force'],item['pub']])
    inner=(1<<32)+int(sig(['night/D2/quotes/v1',sid])[:15],16)
    variants=menu['points'];cells=menu['rows'];w=variants['W'];d=variants['draw'];assert d!=w
    sample=sorted([r for r in cells if r['h']<limit and r['j'] in (w,d)],key=lambda r:(r['h'],r['j']))
    assert len(sample)==2*limit
    for r in sample:assert int(sig(['night/D2/planning/v1',sid,r['h']])[:15],16)==r['key']
    margin=None
    if limit and all(v.get('score')for v in sample):
        margin=fmean(v['score'][1]for v in sample if v['j']==d)-fmean(v['score'][1]for v in sample if v['j']==w)
    result=int(margin is not None and margin>1)
    t=time.perf_counter_ns()-a
    assert sid==menu['identity']and inner==menu['kid']
    return t,result,sum(v['paid']for v in sample)
def main():
    spec=gate.locked();tag=spec['plans']
    p=gate.YARD/tag;f=gate.CH/tag;study=read(gate.YARD/(tag+'-roster.json'))
    lock=read(p/'locked.json');full=read(f/'physical.json')
    assert full['lock']==fh(p/'locked.json')and lock['frozen']==fh(p/'decisions.gz')
    assert full['observations']==fh(f/'observations.gz')and not full['missing']
    assert study['source']==fh(gate.YARD/'registered-wide.json')and study['cost']==fh(gate.YARD/'wide-costs.gz')
    assert lock['keyproof']==fh(p/'replay/readback.gz')
    data=read(gate.YARD/'wide-costs.gz');sheet=read(f/'spec.gz')['roots']
    assert sheet==read(gate.CH/'frozen/plans_dwide.gz')
    assert len(data)==spec['count'] and len(sheet)==study['eligible']
    public=T/'roots'/spec['data'];manifest=read(public/'done.gz')
    rows={a['i']:j for j,a in enumerate(sheet)}
    assert len(rows)==len(sheet)
    # Recompute the public trigger from the fast W menu without consulting the P or W decision.
    for i,r in enumerate(data):
        assert i==r['i']
        z=public/f'items/{i//128:04d}/{i}.gz';assert fh(z)==manifest['files'][str(i)][0]
        record=read(z);m=record['data'][spec['arm']];x=m['outcomes']
        C=m['chosen']is not None and x[m['chosen']][1]=='C'
        reveal=[t[0]for t in m['reveals']if t[1]=='unknown_draw'and t[3]=='card'and len(t[0])==1]
        eligible=C and bool(reveal)and not any(t[1]=='win'for t in x)
        assert eligible==(i in rows)==(r['cause']=='go')
        assert r['fast']==m['bill']['strategy']and r['width']==record['data']['W']['bill']['strategy']
        if eligible:
            v=sheet[rows[i]]
            assert v['paths']['draw']['path']==reveal[0]and v['paths']['W']['path']==x[m['chosen']][0]
            assert v['pub']==record['pub']and v['row']['master']==r['master']
    facts=read(f/'observations.gz');mats=[]
    for i,path,digest,*_ in read(p/'done.gz')['files']:
        assert fh(p/path)==digest and i==len(mats)
        mats.append(read(p/path))
    decisions={(r['i'],r['dose']):r for r in read(p/'decisions.gz')if r['arm']=='W'}
    parts=[];results=[];worlds={x['master']for x in data}
    for k in [0,1,2,4,8]:
        ticks=[];moves=Counter();kept=[]
        for i,r in enumerate(data):
            side=extra=change=0;delta=[0.,0.,0.];choices=None
            if k and i in rows:
                j=rows[i];item=sheet[j];d=decisions[j,'k'+str(k)]
                assert d['paid_k']==k and d['eligible']
                extra,change,side=reselect(item,mats[j],k)
                assert side==d['side_cpu']and change==d['choose2']
                curr=facts[j];assert len(curr)==spec['test']
                for a,b,c in curr:
                    assert b['k']==c['k']
                    if change:
                        moves.update(rescued=c['win']>b['win'],lost=c['win']<b['win'])
                delta=[fmean((c[fld]-b[fld])*sign*change for a,b,c in curr)for fld,sign in [('finish',1),('win',1),('resource',-1)]]
                moves.update(triggers=1,changes=change,hit=delta[0]>0,wrong=delta[0]<0,stable=change and delta[0]==0)
                kept.append(dict(root=i,dose=k,tag=tag,field=r['cell'],alt=change,hp=delta[0],win=delta[1],
                                saved=delta[2],extra_ms=side/1e6,accounting_ns=extra))
            base=r['fast'];g=r['check_ns']if k else 0
            ticks.append([(base+g+side+extra)/1e6,r['width']/1e6,base/1e6,(g+extra)/1e6,side/1e6,*delta])
        metrics=measure(np.asarray(ticks),data,['total_ms','W_ms','fast_ms','gate_ms','deepen_ms','hp','win','potions'])
        rec=dict(k=k,primary=int(k==spec['primary']),n=len(data),donors=len(worlds),active=len(sheet),
              changed=moves['changes'],better=moves['hit'],worse=moves['wrong'],even=moves['stable'],rescue=moves['rescued'],loss=moves['lost'],
              active_hp=sum(x['hp']for x in kept)/len(sheet),**metrics)
        results.append(rec);parts.extend(kept)
        print(k,rec['changed'],*[round(rec[x],6)for x in ('ratio','ratio_low','ratio_high','hp','hp_low','hp_high','active_hp')])
    files={k:put(D/(k+'.csv'),csvtext(x))for k,x in [('WIDTH-BUDGET',results),('WIDTH-CHANGES',parts)]}
    print(put(D/'WIDTH-BUDGET.json',dict(source=fh(gate.YARD/'registered-wide.json'),config=spec,reader=fh(Path(__file__)),
         derived=files,cost=study['cost'],proof=fh(f/'physical.json'),table=fh(p/'decisions.gz'),eligible=study['counts'],
         qualification='Recombined observed policy CPU; dispatch, key preparation and selection charged as high-resolution wall. Conditional evaluation common keys, donor-cluster draws over all prespecified public positions; no independent full-fight strength claim.')))
if __name__=='__main__':main()
