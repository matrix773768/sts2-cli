"""Truth-free numeric interventions followed by strictly separate DEV truth checks."""
from review12 import *
from measures12 import code,stats
from law12 import enumerate_answers
from questions12 import queries,scale,Q
from native12 import battle
from collections import Counter
from evidence12 import load
import copy
def numeric():
    names,h=data('ability','dev')
    roster=read(W/'intervention.json')['roster'];m=load()
    rows=[names.index(x)for x in roster]
    x,z,q=[h[k][rows]for k in ['x','z','q']]
    baseline=m(x,z,q)
    values=baseline['f'].detach().requires_grad_()
    y=m(x,z,q,override=values);g=torch.autograd.grad(y['mu'][:,0].sum()*80,values)[0]
    with torch.no_grad():
        orig=y['mu'][:,0]*80
        changes={}
        def test(v):
            r=m(x,z,q,override=v)
            assert torch.equal(r['latent'],baseline['latent'])
            return dict(hp=(r['mu'][:,0]*80-orig).numpy(),proc=(r['z']-y['z']).abs().flatten(1).amax(1).numpy(),
                     binding=(r['bound']-y['bound']).abs().amax(1).numpy())
        changes['neutral']=test(values)
        for j in range(1,7):
            use=q[:,:,0]==j
            a=values.clone();a[:,:,0][use]=1-a[:,:,0][use]
            t=test(a);t['sensitivity']=g.masked_fill(~use[:,:,None],0.).abs().flatten(1).amax(1).numpy()
            changes[j]=t
        assert sum(np.max(abs(changes[j]['hp']))>.0002 for j in range(1,7))>=2
        swapped=values.roll(4,1)
        changes['mismatched']=test(swapped)
        errs=[]
        for ix in range(40):
            at=torch.randperm(q.shape[1],generator=torch.Generator().manual_seed(ix))
            a=m(x[ix:ix+1],z[ix:ix+1],q[ix:ix+1,at],override=values[ix:ix+1,at])
            errs.append(float(abs(a['mu'][0,0]*80-orig[ix])))
        assert max(errs)<.0002
    save(W/'review/bindings.gz',dict(addresses=roster,baseline=orig.numpy(),changes=changes,errors=errs))
    print('max permutation deviation',max(errs),'peak effects',[np.max(abs(changes[j]['hp']))for j in range(1,7)])
@torch.inference_mode()
def transform():
    m=load();inv=[];mis=[];titles=set();ids=defaultdict(set);precise=defaultdict(set)
    transfers=[];cs=[];decks=[];qv=[];gold=[];masks=[];multi=0;tags=[];duplicates=0
    for p in sorted((W/'natural/dev').glob('*')):
        v=read(p);ctx=net.static(battle(v['id'])['public']['deck']);assert ctx is net.static(battle(v['id'])['public']['deck'])
        for r in v['records']:
            b=r['c'];d=r['nodes'][0]['b'];qs=queries(b)
            renamed=copy.deepcopy(b)
            renamed['bag'].reverse();renamed['discard'].reverse()
            renamed['exhaust'].reverse()
            copies=Counter(sig(c)for c in b['discard'])
            duplicates+=int(any(mul>1 for mul in copies.values()))
            remapped=qs
            names=[e['kind']for e in b['enemies']]
            if len(names)>=2:
                renamed['enemies'].reverse()
                remapped=[q._replace(target=len(names)-1-q.target)for q in qs];multi+=1
            for z in names+[c['kind']for c in net.cards(b)]+[k for k,x in b['powers']]:
                titles.add(z);ids[net.prior.token('card'+z)].add(z);precise[net.tag(z)].add(z)
            a=net.run(m,[b,renamed,renamed],ctx,[qs,remapped,qs])
            err=(a['mu']-a['mu'][0]).abs()*80
            assert float(err[1].max())<.0002
            inv.append(float(err[1].max()));mis.append(float(err[2].max()))
            extra=queries(b,True)
            qlist=extra+[q._replace(horizon=2)for q in qs[1::5]]
            assert not set(map(net.encode,extra))&set(map(net.encode,qs))
            variants=net.run(m,[b,b,b],ctx,[qs,qlist,qs[:1]])
            assert torch.allclose(variants['f'][0,0],variants['f'][2,0],atol=1e-6)
            if not r['trunc']:
                truth=enumerate_answers(r['nodes'],extra)
                unit=[[bool(t),max(t.values(),default=0)]for t in truth]
                transfers.append([p.stem,sig(b),unit,variants['f'][1,:2].tolist()])
            # Six held combinations. None of the following family+predicate pairs occurs in training.
            target=qs[0].target
            novel=[extra[1],Q(2,'maxBlock',target,9),Q(3,'payBoth',target,block=4,subject=qs[6].subject,unit='indicator'),
                Q(4,'substitute',target,9,4,forbid=2),Q(5,'kill',target,unit='indicator',stop='kill or terminal',depth=1),
                Q(6,'grow',target,block=4,subject='Strength',unit='power')]
            if not r['trunc'] and b['enemies'] and 0<b['enemies'][target]['hp']<10**6:
                gold.append([int(bool(u))for u in enumerate_answers(r['nodes'],novel)])
                cs.append(b);decks.append(ctx);qv.append(novel);tags.append([v['id'],sig(b)])
    assert max(map(len,precise.values()))==1 and max(mis)>.0002
    x,z,q=net.pack(cs,decks,qv)
    known=np.load(W/'inputs/ability_train/q.npy')
    for j in range(6):
        fields=[0,1,3,5,6,7,8,9,10,11,12,13]
        contract=q[0,j,fields]
        assert not np.any((known[:,:,fields]==contract).all(-1))
    pred=m(*net.tensors(x,z,q))['f'][:,:,0].numpy()
    bv=((pred-gold)**2).mean(0)
    print('held',pred.shape,bv,'wrong',stats(mis),'collisions',len(titles)-len(ids))
    save(W/'review/transfer.gz',dict(rows=tags,answer=gold,estimate=pred.copy(),contracts=q,brier=bv,primary=transfers,
         valid_rebinding=inv,broken=mis,multi=multi,copies=duplicates,vocabulary=len(titles),
         collisions=[sorted(v) for v in ids.values()if len(v)>1],tag_collisions=len(titles)-len(precise)))
if __name__=='__main__':numeric();transform()

