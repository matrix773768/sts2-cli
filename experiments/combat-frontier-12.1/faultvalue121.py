"""Numerical attacks on the deployed input, same-row reconstructions and evidence transport."""
from pass121 import *
import frozen121 as z
import moments121 as mm
from fault121 import Matrix,clone
def clock_indices(keys,arrays,k):
    return [i for i,r in enumerate(keys)if r[1]!='T'and min(arrays['zm'][i,k,[0,1,2,11]])>0]
def localized(route,leaves,at,dx):
    costs=[]
    for i,leaf in enumerate(leaves):
        key,v,h,near,end,u,l,g,hp=leaf[:9]
        prices=combine(v,h,u,l,g,hp,end,near,dx if i==at else 0.)
        costs.append(prices[route])
    return costs
def contemporaneous(prefix,rows):
    return {k:v for k,v in rows.items()if v['key']==prefix}
def group(rows):
    return [(v['root'],v['donor'])for v in rows]
def stream(key,train):
    return key
def aliases(source):
    return {v['aliases']:v['group']for v in source}
def compute(model,bundle,hidden,offline):
    # Neither side channel reaches the public forward in an intact evaluator.
    with torch.inference_mode():
        args=[torch.tensor(bundle[k],dtype=torch.float32)for k in ('x','public','old')]
        return (model(*args)['mu'][:,0]*80).tolist()
def value():
    from run121 import loadmodel
    gate=Matrix();check=gate.check
    orig=read(W/'wire/chain/w0081Normal/ordinary.gz')
    k=orig['capture'];m=loadmodel('M')
    hid=read(next((W/'wire/chain/w0081Normal').glob('hidden*.gz')))
    def price(f):
        return [f(m,k,a['p']['hp'],u)for a,u in ((orig,0.),(hid,1.))]
    a=price(compute)
    assert a[0]==a[1] and np.allclose(a[0],np.array(k['mu'])[:,0]*80,atol=.0002,rtol=0)
    for field,beta in [('A0 future','hidden'),('A7 W','offline')]:
        op=clone(compute,("return (model","args[1][:,0]+="+beta+"*.002\n        return (model"))
        check(field,orig['key'][0],compute,op,price,a,'public tensor and price')
    items=read(W/'rosters/accept.gz')
    train=read(W/'rosters/train.gz')[0]['seeds'];u=items[0]['seeds'][0]
    check('A0 stream',items[0]['root'],stream,clone(stream,('return key','return train[0]')),
        lambda op:bool(op(u,train)in train),False,'supervision collision')
    splits=rows(f.A/'SPLIT.csv')
    a=next(t for t in splits if t['group']=='train');b=next(t for t in splits if t['group']=='dev')
    check('A0 alias',[a['donor'],b['donor']],aliases,clone(aliases,("v['aliases']:","source[0]['aliases']:")),
        lambda op:op([a,b]).get(a['aliases']),'train','alias partition')
    keys,d=z.fetch('value_dev');_,ub=z.fetch('ability_dev');v=read(F/f'review/outputs/{KB}.gz')
    v={key:np.asarray(y)for key,y in v.items()}
    rows0=read(W/'frozen/ledger.gz')
    def counts(fn):return len(fn(keys,d,0))
    for mode,op in [('TREE',("r[1]!='T'","True ")),('wrong mask',("min(arrays['zm']","arrays['stage'][i,k,3]>0 and min(arrays['zm']"))]:
        check('A5 '+mode,KB,clock_indices,clone(clock_indices,op),counts,len(rows0),'Plan coverage')
    # Same observed H0 for the intact path when the offline answer is perturbed.
    n,h=rows0[0][:2];other=dict(d,stage=d['stage'].copy());other['stage'][n,0,2]+=.125
    check('A5 infer from future',keys[n],z.swaps,clone(z.swaps,("d['z'][:,0].astype(float)*80",
          "d['stage'][:,j,2]*80+d['stage'][:,j,0]*25-d['stage'][:,j,1]*15")),
          lambda fn:round(float(fn(other,v,0)[n,3]-fn(d,v,0)[n,3]),4),0.,'H0 must not react')
    check('A5 scale',keys[n],z.swaps,clone(z.swaps,('(0,25)','(0,15)')),
          lambda fn:round(float(fn(d,v,0)[n,6]),4),round(v['z'][n,0,0]*25.,4),'paid physical')
    q=ub['q'];bad=np.argwhere(v['f'][:,:,2]<-.0001)[0];i,j=map(int,bad)
    check('A5 negative second',[i,j],mm.violations,clone(mm.violations,('-x,-y,','-x,y*0,')),
          lambda fn:bool(fn(v['f'],q)[i,j,3]>0),True,'negative m2 diagnostic')
    new=v['f'].copy();new[0,0]=[0,1,3];new[0,6]=[.5,3,0]
    test=mm.repair(new,q,'cone')
    assert np.allclose(test[0,0],0)and np.allclose(test[0,6],[.5,.5,.5])
    impossible=q.copy();impossible[:,7,8]=99
    assert not any(i==6 and j==7 for i,j,_ in mm.order(impossible))
    assert not any(i==16 and j==17 and np.any(mask&(q[:,16,2]!=q[:,17,2]))for i,j,mask in mm.order(q))
    p=next(r for r in (W/'common').glob('*.gz')if len(read(r)['leaves'])>=2)
    t=read(p);sub=t['leaves'][:2]
    def shock(fn):return list(np.round(np.subtract(fn(2,sub,0,1.),fn(2,sub,0,0.)),6))
    check('A6 disconnect',p.stem,localized,clone(localized,('dx if i==at else 0.','0.')),shock,[1.,0.],'delta H')
    check('A6 sibling',p.stem,localized,clone(localized,('dx if i==at else 0.','dx')),shock,[1.,0.],'delta sibling')
    check('A6 twice',p.stem,localized,clone(localized,('dx if i==at else 0.','2*dx if i==at else 0.')),shock,[1.,0.],'coefficient')
    for sign in (-1.,1.):
        for i in range(6):
            expect=[sign if i in (2,4)else 0,0]
            assert np.allclose(np.subtract(localized(i,sub,0,sign),localized(i,sub,0,0.)),expect)
    # Recalculate the actual E12 and H scores using the stale historical address as the mutation.
    root=read(F/'review/align_failure.json')[0][0]
    aligned=read(F/f'aligned2/{root}.gz');alltrials=read(F/f'aligned/{root}.gz')['trials']
    x=read(old.W/f'fixed/{root}.gz')
    def evidence(fn):
        eng=rt.Revised(ev.load())
        eng.trials=fn(aligned['key'],alltrials)
        return list(np.round(same(x,eng)['c'],4))
    check('A6 future fill',root,contemporaneous,clone(contemporaneous,("if v['key']==prefix",'if True')),
        evidence,list(np.round(aligned['proof']['steps'][0]['values'],4)),'first decision prices')
    chosen=read(W/'rosters/accept.gz')
    check('A7 omit ties',chosen[0]['root'],group,clone(group,('in rows]','in rows if len(v["actions"])>1]')),
        lambda fn:len(fn(chosen)),len(read(W/'confirm.json')['subset']),'all fixed roots')
    check('A7 duplicate columns',chosen[0]['root'],stream,clone(stream,('return key','return key//2')),
        lambda fn:len(set(fn(x,[])for x in chosen[0]['seeds'])),16,'unique worlds')
    save(W/'v4/fault/price.gz',gate.data);print(list(gate.data))
if __name__=='__main__':value()
