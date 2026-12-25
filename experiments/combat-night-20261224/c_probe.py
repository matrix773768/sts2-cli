"""Offline C cost and numerical sensitivity. Return only original values to the exchange.
Every menu is a forced-prefix cut at a decision already played in F4. No new complete fights.
"""
from nchance import *
import fixedexact,numpy as np,inspect
from ncp import csvtext
def layer(net,table,indices,groups,torch):
    # Independent projection only. Reuse ends at this batch. New lookup for each tensor table.
    ids,remap=np.unique(indices.numpy().ravel(),return_inverse=True)
    r=table[torch.from_numpy(ids).long()]
    x=net.encode(torch.cat([net.ids(r[:,1:4].long()).flatten(-2),r[:,4:]],-1))
    ix=torch.from_numpy(remap).view(indices.shape)
    g=r[:,0].long()[ix]
    x=x[ix]
    def pool(z):
        return z.new_zeros((len(z),groups,z.size(-1))).scatter_add_(1,g.unsqueeze(-1).expand_as(z),z*(indices!=0).unsqueeze(-1))
    pooled=pool(x)/5
    local=torch.cat((x,pooled.gather(1,g.unsqueeze(-1).expand_as(x))),-1)
    p=pool(net.player(local))[:,0]/5
    e=pool(net.enemy(local))[:,1:]/2
    alive=pool(torch.ones_like(x[:,:,:1]))[:,1:]>0
    each=net.read(torch.cat((e,e.sum(1,keepdim=True).expand_as(e)/3,p[:,None].expand_as(e)),-1))
    return net.head(torch.cat((p,(each*alive).sum(1)),1)).flatten()
def duplicate(forward,table,indices,g,torch):
    rows={};first=[];map_=[]
    for i,r in enumerate(indices.numpy()):
        k=r.tobytes()
        if k not in rows:
            rows[k]=len(first);first.append(i)
        map_.append(rows[k])
    if len(first)==len(indices):return forward(table,indices,g)
    return forward(table,indices[first],g)[map_]
def attach(lane,key):
    sc=lane.sc;live=sc.model.forward;entry=sc.values
    def observe(table,idx,groups):
        t=time.perf_counter_ns()
        result=live(table,idx,groups)
        batch[-1].update(net_ns=time.perf_counter_ns()-t,tensor=(table,idx,groups),raw=result)
        return result
    def values(boards,deck,*a,**kw):
        context=getattr(sc.local,'rows',None)
        hit=0;checked=0
        # ExactScore.PublicRows.encode checks this key before its 256-entry recency eviction.
        if kw.get('indexed')is None and context is not None and hasattr(context,'boards') and len(context.table)<=50000:
            from collections import OrderedDict
            keys=OrderedDict.fromkeys(context.boards);dk=orjson.dumps(deck)
            for b in boards:
                if b.get('terminal')is True:continue
                checked+=1
                k=(dk,orjson.dumps(b))
                if k in keys:hit+=1;keys.move_to_end(k)
                else:
                    keys[k]=True
                    if len(keys)>256:keys.popitem(last=False)
        item=dict(name=key,boards=boards,hit=hit,observed=checked,deck=deck,net_ns=0)
        batch.append(item)
        now0=time.perf_counter_ns()
        result=entry(boards,deck,*a,**kw)
        item.update(value_ns=time.perf_counter_ns()-now0,values=result)
        return result
    sc.model.forward=observe
    sc.values=values
def setup(f,slots,mask):
    global current,batch,pt
    import torch
    pt=torch;current=f;batch=[]
    boot(f,slots,mask)
    assert torch.get_num_threads()==1
    for name,lane in lab.live.nv.LAB.lanes.items():
        assert lane.deployment=='reference'and not lane.client
        attach(lane,name)
    put(f/'ready'/str(lab.slot),dict(pid=os.getpid(),clock=now()))
def compare(v,a):
    x=np.asarray(v)
    y=np.asarray(a)
    distance=np.abs(y-x)
    return dict(max_abs=float(distance.max()),changed=int(np.sum(x!=y)),top=int(x.argmax()!=y.argmax()),
         order=int(not np.array_equal(np.argsort(-x,kind='stable'),np.argsort(-y,kind='stable'))),
         gap=int(np.sum((x>=x.max()-.5)!=(y>=y.max()-.5))))
def features(data,seen):
    t,idx,g=data
    x=t[idx.long()].numpy()
    used=idx.numpy()!=0
    h=Counter()
    for u,row in enumerate(x):
        # Tensor byte equality including the actual padding and groups.
        key=(g,tuple(row.shape),row.tobytes())
        h['row']+=1
        for k in ['root','turn','fight']:
            cache=seen[k];h['same_'+k]+=int(key in cache);cache.add(key)
        for b in row[used[u]]:
            raw_x=b.tobytes();h['valid']+=1
            for k in ['unit_root','unit_turn','unit_fight']:
                cache=seen[k];h[k]+=int(raw_x in cache);cache.add(raw_x)
    h['capacity']=int(used.size)
    return h
def price(cell,mark,seen,spin):
    lane=lab.live.nv.LAB.lanes[cell['name']]
    net=lane.sc.model;forward=lane.reference_forward
    t,ix,g=cell['tensor'];v=cell['raw']
    assert net.training==False and len(v)==len(ix)
    assert net is forward.__self__
    hp=[b['hp']for b in cell['boards']if not b.get('terminal')]
    y=[float(a)-float(b)for a,b in zip(hp,v.tolist(),strict=True)]
    z=[q for b,q in zip(cell['boards'],cell['values'],strict=True)if not b.get('terminal')]
    assert np.allclose(y,z,rtol=0,atol=1e-5)
    record=dict(mark,lane=cell['name'],rows=len(ix),encoding=cell['value_ns']-cell['net_ns'],runtime=cell['net_ns'],
        hits=cell['hit'],checked=cell['observed'],dims=[len(ix),int(ix.size(1)),int(g)],model=type(net).__name__)
    f=features(cell['tensor'],seen);record.update(f)
    order0=['repeated','entity','same_row'];errors={};clocks=defaultdict(Counter);nested=[]
    def test(k,idx):
        if k=='entity':return layer(net,t,idx,g,pt)
        if k=='same_row':return duplicate(forward,t,idx,g,pt)
        return forward(t,idx,g)
    for h in range(2):
        for key in order(order0,spin+h):
            timer=time.perf_counter_ns();q0=time.thread_time_ns()
            s=test(key,ix)
            clocks[key].update(ns=time.perf_counter_ns()-timer,cpu=time.thread_time_ns()-q0)
            cnt=int(np.sum(s.numpy().view('u4')!=v.numpy().view('u4')))
            vals=[float(hh)-float(w)for hh,w in zip(hp,s.tolist(),strict=True)]
            score=compare(z,vals)
            full=list(cell['values']);j=0
            for j0,b in enumerate(cell['boards']):
                if not b.get('terminal'):full[j0]=vals[j];j+=1
            allowed=[j0 for j0,b in enumerate(cell['boards']) if not b.get('terminal') or b['hp']>0]
            assert allowed
            choose=lambda x:max(allowed,key=x.__getitem__)
            score.update(bits=cnt,full_top=int(choose(full)!=choose(cell['values'])),
                         all_order=int(not np.array_equal(np.argsort(-np.asarray(full),kind='stable'),
                                                       np.argsort(-np.asarray(cell['values']),kind='stable'))))
            if key=='repeated':assert cnt==0
            assert errors.setdefault(key,score)==score
    if len(ix)>=16:
        # Nested prefixes of the original padded tensor. Group shape and table fixed.
        for n in sorted({1,4,8,16,min(len(ix),32),min(len(ix),64),min(len(ix),128),len(ix)},reverse=bool(spin%2)):
            for key in order(order0,spin+n):
                prefix=ix[:n];t0=time.perf_counter_ns()
                s=test(key,prefix)
                cost=time.perf_counter_ns()-t0
                nested.append([n,key,cost,float((s-v[:n]).abs().max())])
    return dict(record,errors=errors,clock=dict(clocks),nested=nested)
def job(call):
    m,rows,pin,num=call
    p=T/'fixed/f4/receipts'/m[:2]/(m+'.gz')
    assert fh(p)==pin
    selected=set(rows)
    have=[];out=[];used=Counter();checks=Counter()
    with pt.inference_mode():
        for x,t in fixedexact.select(p,selected):
            assert t['verified'] and t['verification']=='FULL'
            rank=x['rank'];arm=x['arm'];q=rows[x['key']]
            b=fixed(int(q['legacy']));w=t['world'];assert b['seed']==x['seed'] and b['idx']==x['j']
            assert t['seed']==w['world'] and sig(w['tape'])==x['tape']
            have.append(x['key'])
            memo={k:defaultdict(set)for k in ('turn','fight','unit_turn','unit_fight')}
            for step,original in enumerate(w['search_log']):
                turn=original['turn'];where=original['step'];batch.clear()
                prefix=w['tape'][:where];config=dict(policy(arm),nticks=True)
                if prefix:config['tx_force']=prefix
                result=cut(b,config);z=head(result)
                for k in ['options','scores','chosen','chance_override','has_reference','step','count','stats','co']:
                    assert z.get(k)==original.get(k),(arm,rank,step,k)
                checks.update(decisions=1)
                ends=[v['end']for v in z['options']]
                root={}
                for ix,c in enumerate(batch):
                    name=c['name']
                    group='regular' if c['boards']==ends and len(ends)>=2 else 'others'
                    if 'tensor'not in c:
                        assert all(b['terminal'] for b in c['boards'])
                        checks.update(no_value=1)
                        continue
                    # Match groups and model/lane before comparing tensor items.
                    if name not in root:root[name]={'root':set(),'unit_root':set()}
                    keys={k:cache[name,turn if k.endswith('turn')else 0]for k,cache in memo.items()}
                    info=price(c,dict(arm=arm,rank=rank,step=step,turn=turn,channel=group),{**root[name],**keys},rank+ix+step)
                    out.append(info)
                checks.update(forwards=sum('tensor'in v for v in batch),rows=sum(len(v['raw'])for v in batch if 'raw'in v))
            batch.clear()
    assert sorted(have)==sorted(selected)
    key=f'ledger/{m}.gz'
    return [m,key,put(current/key,dict(rows=out,counts=checks,keys=have)),dict(checks)]
def run(tag,size):
    # Accepted development prefix of DEEP-1; no access to held-out positions.
    n=int(size)
    assert tag.isalnum() and n in (8,32,64,128)
    f=T/'cprobe'/tag;p=T/'fixed/f4'
    assert not read(p/'verified.json')['unresolved']
    keys=defaultdict(dict);digests=read(p/'done.gz')['groups']
    table={int(x['rank']):x for x in first(1024)}
    for x in read(p/'matrix.gz'):
        if x['rank']>n or x['arm']not in ('P','N2816m28'):continue
        keys[x['master']][x['key']]=dict(rank=x['rank'],arm=x['arm'],legacy=table[x['rank']]['i'])
    assert sum(len(v)for v in keys.values())==n*2
    prepare(f,'n12','C forward cost only. forced decision cut, original deployment always returned')
    spec=put(f/'lock.json',dict(code=fh(Path(__file__)),source=fh(p/'verified.json'),n=n,work=sig(keys),role='engineering'))
    rows,stats=parallel(f,5,0,setup,job,[(m,k,digests[m],n)for m,k in keys.items()],900)
    print(put(f/'done.gz',dict(spec=spec,files=sorted(rows),bill=stats)),stats)
