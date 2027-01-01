"""Raw-multiplicity integration at pre-draw C and after a committed Pommel Strike."""
from law12 import *
import itertools
from measures12 import *
from native12 import battle,Probe,moves
from review12 import torch,net,model
from witness12 import Decoder,action as features
from solve12 import weighted,common,tests
def mixture(weights,means,vs):
    assert len(weights)==len(means)==len(vs) and abs(sum(weights)-1)<1e-10 and all(x>0 for x in weights)
    y=np.dot(weights,means)
    return float(y),float(np.dot(weights,vs+(means-y)**2))
def action_check(head,m,ctx,nodes,Q0,choices):
    # Fresh legal menu, features and task at each observed post-draw state.
    lines=[]
    for j,x in enumerate(nodes):
        if j>0:break
        actions=[(v['a'],i) for i,v in enumerate(nodes) if v.get('p')==j and 'stop'not in v and not v.get('error')]
        if not actions:continue
        act=torch.tensor([[features(x,a,Q0,0,0)for a,i in actions]],dtype=torch.float32)
        out=net.run(m,[x['b']],ctx,[[Q0]])
        v=head(out,act)[0];order=torch.argsort(v,descending=True,stable=True).tolist()
        lines=[(actions[a][0],float(v[a]),actions[a][0]in choices)for a in order]
    return lines
def summary(nodes,qs):
    t=enumerate_answers(nodes,qs)
    assert len(t)==len(qs)
    vals=[]
    for q,ys in zip(qs,t):
        v=(min if q.op in ('minPaid','pressure')else max)(ys.values(),default=0)
        vals.append([int(bool(ys)),v,v**2])
    return vals,t
@torch.inference_mode()
def run():
    tests()
    assert mixture([.5,.5],np.array([2,10]),np.array([4,16]))==(6,26)
    assert mixture([.5,.5],np.array([4,10]),np.array([4,16]))[0]==7
    folder=W/'models/KB_120_full'
    m=model(folder);head=Decoder(24)
    head.load_state_dict(torch.load(folder/'w.pt',weights_only=True));head.eval()
    data=[];active=[]
    with closing(Probe()) as pr:
        for p in sorted((W/'exact').glob('active*.gz')):
            x=read(p);k=x['k'];s=x['prefix'];b=x['b'];a=x['act']
            ctx=net.static(battle(k)['public']['deck'])
            left=lambda c:sig({key:v for key,v in c.items() if c['kind']!='Stomp' or key not in ['cost','cost_modifiers']})
            dist=Counter(left(c)for c,n in b['bag']for _ in range(n))
            assert len(dist)>1 and set(dist)==set(x['support'])
            qs=[Q(1,'joint',damage=6,block=5,depth=2),Q(2,'maxBlock',damage=6,depth=2)]
            obs=[];best=[]
            for card,y in x['support'].items():
                key=y['key'];proof=pr(k,s+[a],depth=2,cap=4096,fork=[len(s),key])
                nodes=proof['nodes'];b1=nodes[0]['b']
                assert nodes==y['nodes'] and not proof['unresolved'] and card==left(b1['hand'][-1])
                assert dist[card]==y['n']
                verify(nodes,qs,y['ans'],False)
                ys,sol=summary(nodes,qs)
                choices={moves(nodes,i)[0]for i in sol[1] if i}
                order=action_check(head,m,ctx,nodes,qs[1],choices)
                obs.append(dict(card=card,n=dist[card],p=dist[card]/dist.total(),state=sig(b1),answers=ys,W=order,choices=sorted(choices)))
                best.append((dist[card]/dist.total(),bool(sol[1]),ys[1][1]))
            assert np.allclose(weighted(best)[0],x['truth'][0])
            active.append(dict(path=p.name,id=k,s=s,act=a,branches=obs,moments=weighted(best)[0]))
        for f in sorted((old.W/'exhaustive').glob('*.gz')):
            v=read(f);k=f.stem.split('_')[0];s=v['tape'];c=v['c']
            assert not c['top'] and not c['bottom'] and not c['hand']
            qs=queries(c);ctx=net.static(battle(k)['public']['deck'])
            deck=[sig(item)for item,n in c['bag']for _ in range(n)]
            dist=Counter(itertools.permutations(deck,5));mass=dist.total()
            assert mass==math.perm(len(deck),5)
            ds=[];raw=[];branches=[];probs=[];truth=[]
            for r in v['support']:
                y=pr(k,s,3,4096,fork=[len(s)-1,r['key']]);n=y['nodes']
                assert not y['unresolved'] and y['trail'][-1]['cuts'][0][0]==c
                b=n[0]['b'];word=tuple(sig(x)for x in b['hand'])
                assert r['item']['d']['board']==b and dist.pop(word)==r['count']
                z,paths=summary(n,qs)
                prob=r['count']/mass;ds.append(b);probs.append(prob);truth.append(z)
                paths=[moves(n,next(iter(t)))if t else None for t in paths]
                branches.append(dict(key=r['key'],state=sig(b),n=r['count'],p=prob,witness=paths,truth=z,tree=sig(n)))
            assert not dist and np.isclose(sum(probs),1)
            from questions12 import scale
            factor=np.array([[1,scale(q),scale(q)**2]for q in qs])
            Z=net.run(m,ds,ctx,[qs]*len(ds))
            exp=lambda X:np.tensordot(np.asarray(probs),np.asarray(X),axes=1)
            target=exp(truth);est=exp(Z['f'].numpy())*factor
            for d in range(len(qs)):
                assert np.allclose(weighted([(p,t[d][0],t[d][1])for p,t in zip(probs,truth)])[0],target[d])
            z=net.run(m,[c],ctx);responses=z['f']
            versions=[{},dict(override=torch.tensor((target/factor)[None],dtype=torch.float32)),dict(mask=True),dict(override=responses.roll(1,1))]
            changes=[]
            for kw in versions:
                a=net.run(m,[c],ctx,**kw)
                changes.append([float(a['mu'][0,0])*80,float(a['var'][0,0])*6400,a['z'][0].tolist()])
            means=Z['mu'][:,0].numpy().astype(float)*80
            vs=Z['var'][:,0].numpy().astype(float)*6400
            mu,var=mixture(probs,means,vs)
            assert abs(exp(vs+means*means)-mu*mu-var)<1.e-7
            for row,my,vv in zip(branches,means,vs):row.update(mu=my,var=vv)
            # Also back up synthetic observations of the target variable itself.
            yd=np.array(truth)[:,3,1];m1,m2=mixture(probs,yd,np.zeros(len(yd)))
            assert np.allclose([m1,m2],[target[3,1],target[3,2]-target[3,1]**2])
            data.append(dict(id=k,stem=f.stem,c=sig(c),mass=mass,branches=branches,truth=target,C=responses[0].numpy()*factor,
                D=est,change=changes,total=[mu,var],within=exp(vs).item(),block_backup=[m1,m2]))
            print(f.stem,len(ds),mass,changes[1][0]-changes[0][0],flush=True)
    save(W/'review/chance.gz',dict(start=data,active=active))
if __name__=='__main__':run()
