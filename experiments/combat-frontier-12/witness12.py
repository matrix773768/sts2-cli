"""Offline conditional action training, never imported by the public evaluator."""
from dataset12 import *
from net12 import torch,nn,mlp
import re
class Decoder(nn.Module):
    def __init__(self,w):
        super().__init__()
        self.fn=mlp(3*w+8,w*2,1)
    def forward(self,out,act,noq=False):
        a=out['a'];idx=torch.arange(len(a))[:,None]
        card,target=act[:,:,0].long(),act[:,:,1].long()
        feat=act[:,:,2:]
        h=out['g'] if noq else out['latent'][:,0]
        if noq:feat=feat*feat.new_tensor([1,1,1,1,0,0,0,0])
        return self.fn(torch.cat((a[idx,card],a[idx,(target-1).clamp_min(0)]*(target>0).unsqueeze(-1),
           h[:,None,:].expand(-1,card.shape[1],-1),feat),2)).squeeze(-1)
def action(x,a,q,spent,played):
    b=x['b'];op=x['m'][a]
    enemy=re.search(r'target: Some\((\d+)\)',op)
    target=int(enemy[1])+1 if enemy else 0
    if op.startswith('PlayCard'):
        k=index(op);c=b['hand'][k];idx=len(b['enemies'])+k
        d,block,cost,kind=c['damage'],c['block'],c['cost'],c['kind']
    else:
        pos=re.search(r'option: Some\((\d+)\)',op)
        k=int(pos[1]) if pos else -1;idx=len(net.prior.project(b)[0])+k if k>=0 else 0
        options=b['choice']['options']
        if k>=len(options):idx=0;k=-1
        kind=options[k][0]if k>=0 else ''
        d=block=cost=0
    return [idx,target,d/10,block/10,cost/3,int(bool(b['choice'])),int(q.subject==kind),int(target==q.target+1),spent/10,played/3]
def tasks(group):
    ref={r['root']:r for r in read(W/f'labels/{group}.gz')}
    for v in steps(group):
        for r in v['records']:
            root=sig(r['nodes'][0]['b'])
            if r['trunc']:continue
            yield v['id'],v['donor'],v['tape'][:r['start']],r['nodes'],queries(r['c']),ref[root]['rows']
    for p in sorted((W/f'mechanism/{group}').glob('*')):
        v=read(p)
        if not v['trunc']:yield v['id'],v['donor'],v['prefix'],v['nodes'],[Q(*q)for q in v['qs']],v['ans']
def residual(f,j,q,plays):
    b=f[j]['b'];e=b['enemies'];orig=f[0]['b']['enemies'][q.target]
    done=orig['hp']-e[q.target]['hp'] if len(e)>q.target and e[q.target]['kind']==orig['kind'] else 0
    return q._replace(damage=max(0,q.damage-done),depth=q.depth-plays[j])
def produce(group):
    seen=set();census=Counter();frozen=[]
    for k,donor,prefix,f,qs,answers in tasks(group):
        paths,used,plays,lost,legal,stops=expand(f)
        root=sig(f[0]['b'])
        if root in seen:continue
        seen.add(root)
        candidates=[]
        for i,(q,u)in enumerate(zip(qs,answers)):
            if not u['hits']:census['none']+=1;continue
            if 0 in u['hits']:census['already']+=1;continue
            success=set(u['hits'])
            for j in reversed(range(1,len(f))):
                if j in success:success.add(f[j]['p'])
            if not any(j not in success for _,j in legal.get(0,[])):census['all']+=1;continue
            many=min(len(paths[j])for j in u['hits'])>1
            candidates.append((not many,census['Q'+str(q.family)],sig([root,i]),i,success))
        if not candidates:continue
        census['use']+=1
        for it,(single,_,_,i,good)in enumerate(sorted(candidates,key=lambda x:x[:3])[:2 if group=='train' else 1]):
            q=qs[i];census['Q'+str(q.family)]+=1
            if not single:census['multi']+=1
            if group=='dev':
                frozen.append(dict(root=root,id=k,donor=donor,prefix=prefix,idx=i,q=list(q),multi=not single,hits=answers[i]['hits']))
            for j in sorted(good):
                if j in answers[i]['hits']or j not in legal:continue
                options=legal[j]
                if not any(n in good for a,n in options)or all(n in good for a,n in options):continue
                if len(options)>48:raise ValueError(len(options))
                ask=residual(f,j,q,plays)
                act=np.zeros((48,10));labels=np.zeros(48)
                for a0,(a,n)in enumerate(options):
                    act[a0]=action(f[j],a,ask,lost[j],plays[j])
                    labels[a0]=1 if n in good else -1
                yield [k,'first'if j==0 else 'step',donor,root,i,j],f[j]['b'],[ask],dict(act=act,good=labels)
                if j:break
    print('W census',group,census,flush=True)
    if group=='dev':save(W/'witness_dev.json',frozen)
if __name__=='__main__':
    for g in ('dev','train'):arrays('witness_'+g,produce(g))
