"""Verify committed public programs only. This process may not read any scoring worlds or labels."""
from exam_spec import *
from flat import Flat,seed_all,torch
import copy
def fetch(h,manifest,name):
    path=h/(name+'.gz')
    assert manifest[name]==fh(path)
    return unpack(path)
def read_utterance(h,g,model,seed,stage,key):
    f=code_path(h,model,seed,stage,key)
    assert fh(f)==g[f.relative_to(h).as_posix()]
    return unpack(f)
def splice(tree,inputs):
    if 'leaf'in tree:
        ranked=sorted([(sum(x!=y for x,y in zip(z,inputs)),z,word)for z,word in tree['leaf']])
        return tuple(ranked[0][2])
    inside=splice(tree['left'],[inputs[k]for k in tree['I']])
    outer=splice(tree['right'],[inputs[k]for k in tree['J']])
    full=[]
    for i in outer:
        if i==tree['hole']:full.extend(inside)
        else:full.append(i)
    return tuple(full)
def basis(m,q,signal):
    ctrl=list(q[3:]);k=m['axis']
    use=ctrl[k]in m['look']
    ctrl[k]=ctrl[k]*3+(signal if use else 2)
    return ((LOOK,)if use else ())+splice(m['tree'],ctrl)
def complete(lex,q,t):
    ret=[]
    for x in t:
        if NUM<=x<=NUM+2:
            z=lex.get(q[x-NUM])
            if z is None:return ((LOOK,) if t[:1]==(LOOK,)else ())+ (NUM+10,)
            ret.extend(z)
        else:ret.append(x)
    return tuple(ret)
def dictionary(m,support):
    lex={i:tuple(code)for i,code in m['keys']}
    scores=defaultdict(Counter)
    for q,s,code in support:
        missing=[z for z in q[:3]if z>=0 and z not in lex]
        if len(missing)!=1:continue
        x=missing[0];marker=q[:3].index(x)+NUM
        t=basis(m,q,s)
        frame=complete({**lex,x:(marker,)},q,t)
        if marker not in frame:continue
        start=frame.index(marker)
        for end in range(start+1,len(code)+1):
            part=tuple(code[start:end])
            if complete({**lex,x:part},q,t)==tuple(code):scores[x][part]+=1
    for x,a in scores.items():lex[x]=max(a,key=a.get)
    return lex
def symbolic(m,support,calls,reply):
    lex=dictionary(m,support)
    cache={}
    for (q,s),program in zip(calls,reply,strict=True):
        trigger=q[m['axis']+3]in m['look']
        assert trigger==(program[0]==LOOK)
        bit=s if trigger else 2
        key=tuple(q[3:])+(bit,)
        if key not in cache:cache[key]=basis(m,q,bit)
        assert complete(lex,q,cache[key])==tuple(program)
    return (0,len(support),sum(len(c)for q,bit,c in support)),0,0,0
def encode_public(q):
    return [22 if int(k)==-1 else int(k)for k in q]
def rebuild(net,rows):
    if not rows:return net,(0,0,0)
    clone=copy.deepcopy(net)
    clone.rnn.flatten_parameters()
    clone.train()
    token=rows[0][0][0]
    assert 12<=token<=21 and all(r[0][0]==token for r in rows)
    width=max(len(t[2])for t in rows)
    labels=torch.tensor([code+[-100]*(width-len(code))for q,s,code in rows],device='cuda')
    obs=torch.tensor([s for q,s,c in rows],device='cuda')
    x=torch.tensor([encode_public(q)for q,s,c in rows],device='cuda')
    ids=np.repeat(np.arange(1),1024)
    ids[:]=np.arange(1024)%len(rows)
    np.random.default_rng(1933).shuffle(ids)
    batch=torch.tensor(ids.reshape(-1,16),device='cuda')
    params=list(clone.parameters())
    emb=clone.entity.weight
    opt=torch.optim.AdamW([dict(params=[emb],lr=.08),dict(params=[v for v in params if v is not emb],lr=.000075)],weight_decay=0.,fused=True)
    for select in batch:
        opt.zero_grad(set_to_none=True)
        loss=clone(x[select],obs[select],labels[select])
        loss.backward()
        emb.grad[:token].zero_();emb.grad[token+1:].zero_()
        torch.nn.utils.clip_grad_norm_(params,1.)
        opt.step()
    assert torch.equal(emb[:token],net.entity.weight[:token])and torch.equal(emb[token+1:],net.entity.weight[token+1:])
    return clone.eval(),(64,1024,int(sum(len(c)for q,s,c in rows)*(1024//len(rows))))
@torch.inference_mode()
def logit_proof(m,calls,output):
    # Examine the choices along the signed history. Batched teacher forcing ignores future positions.
    main={};extra={}
    for (q,s),ys in zip(calls,output,strict=True):
        a=tuple(q)
        assert 0<len(ys)<=WIDTH and (ys[-1]==STOP or len(ys)==WIDTH)and STOP not in ys[:-1]
        if ys[0]==LOOK:
            assert extra.setdefault((a,s),ys)==ys
            ys=[LOOK]
        assert main.setdefault((a,2),ys)==ys
    tested=0;checks=0;delta=0;slow=0
    for entries in (main,extra):
        order=sorted(entries)
        for i in range(0,len(order),512):
            chunk=order[i:i+512]
            programs=[entries[k]for k in chunk]
            length=max(map(len,programs))
            codes=torch.tensor([c+[-1]*(length-len(c))for c in programs],device='cuda')
            public=torch.tensor([encode_public(q)for q,s in chunk],device='cuda')
            sense=torch.tensor([s for q,s in chunk],device='cuda')
            c=m.encoder(torch.cat([m.entity(public[:,:3]).reshape(len(chunk),-1)]+[e(public[:,3+j])for j,e in enumerate(m.misc)],dim=1))
            # Use only the verified first action to release an observation, never subsequent LOOKs.
            x=torch.zeros_like(codes);x[:,0]=NUM;x[:,1:]=codes[:,:-1].clamp_min(0)
            visible=torch.full_like(x,2)
            if length>1:visible[:,1:]=torch.where(codes[:,:1]==LOOK,sense[:,None],2)
            features=torch.cat([c[:,None].expand(-1,length,-1),m.act(x),m.sense(visible)],-1)
            logits=m.out(m.rnn(features)[0])
            arg=logits.argmax(-1)
            count=int(((codes>=0)&(codes!=arg)).sum())
            tested+=int((codes>=0).sum())
            if count:
                # Different sequence shapes may round differently. Match published single-step shape exactly.
                slow+=1;delta+=count
                state=None
                for pos in range(length):
                    inp=torch.cat([c.unsqueeze(1),m.act(x[:,pos:pos+1]),m.sense(visible[:,pos:pos+1])],dim=2)
                    h,state=m.rnn(inp,state)
                    y=m.out(h)[:,0].argmax(-1)
                    assert ((codes[:,pos]<0)|(y==codes[:,pos])).all()
                    checks+=1
    return tested,delta,slow
def inspect(live):
    cfg=js('control-lock.json')
    assert fh('control_proof.py')==cfg['script']
    home,c=run_id(live)
    if live:
        assert not Path('revealed.json').exists()and not (home/'scores.json').exists()
        assert cfg['candidate']==fh('candidate-lock.json')
    assert 'keeper' not in sys.modules and 'lesson' not in sys.modules
    manifest=js(home/'sent.json');products=js(home/'predictions.json')
    calls={'general':fetch(home,manifest,'questions')};demos={}
    for w in c['words']:
        calls[w]=fetch(home,manifest,'challenge'+w)
        demos[w]=fetch(home,manifest,'train'+w)
    trace=[];start=time.perf_counter()
    for arm,seed,step in reversed(list(loops(c))):
        tic=time.perf_counter()
        if arm=='flat':
            seed_all(seed)
            f=D/f'learn/flat/{seed}/{step}.pt'
            net=Flat().to('cuda')
            net.load_state_dict(torch.load(f,weights_only=True,map_location='cuda')['weights'])
            net.eval()
        else:
            f=D/'bind'/('0'if arm=='bind'else'32')/str(seed)/('%05d.json'%step)
            net=js(f)['model']
        if live:assert fh(f)==c['weights'][f.relative_to(D).as_posix()]
        for name in reversed(list(tests(c,step))):
            z=read_utterance(home,products['files'],arm,seed,step,name)
            support=[];queries=calls['general']
            if name!='general':
                w,n=name[1:].split('-')
                support=demos[w][:int(n)]
                queries=calls[w]
            act=z['code']
            if arm=='flat':
                copy_net,fees=rebuild(net,support)
                tested,delta,fallback=logit_proof(copy_net,queries,act)
            else:
                fees,tested,delta,fallback=symbolic(net,support,queries,act)
            assert fees==tuple(z['meter'][k]for k in ['steps','presentations','labels'])
            trace.append(dict(arm=arm,seed=seed,step=step,packet=name,answers=len(act),positions=tested,changed_shape=delta,exact_batch=fallback,updates=fees[0],presentations=fees[1],labels=fees[2]))
        safety()
        if live:
            state('control audit',arm,f'read-only reverse pass {seed} {step}',None)
            assert not Path('PAUSE').exists()
            if left()<2900:break
    answers=sum(r['answers']for r in trace)
    data=dict(lock=fh('control-lock.json'),intel=fh(home/'predictions.json'),packets=len(trace),all=products['rows'],passed=answers,complete=answers==products['rows'],totals={k:sum(r[k]for r in trace)for k in ['positions','changed_shape','exact_batch','updates','presentations','labels']},seconds=time.perf_counter()-start)
    if live:
        data['proof']=table('exam-controller',trace)
        print(put('control-audit.json',data),answers,data['complete'])
    else:
        assert data['complete']
        print('dress',data)
if __name__=='__main__':
    k=sys.argv[1]
    assert k in ('live','dress')
    with job('control-proof-'+k):inspect(k=='live')
