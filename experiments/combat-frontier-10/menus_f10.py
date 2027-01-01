"""Freeze public feature groups. Selection uses public computations only."""
from bridge_f10 import *
from flow10 import Flow,compute,methods,roll
def strip(q):
    return dict(board=q['board'],actions=q['actions'],events=[{k:e.get(k)for k in ('prefix','reveal_action','binding','event')}for e in q['prefixes'] if e.get('event')])
def make(q,words,known,cols,flows):
    return dict(public=strip(q),words=words,known=known,columns=cols,flows=flows)
def source(k):return get(W/'features'/(k+'.gz'))
def request(r,indices,count):
    return {k:r[k] for k in ('root','case','step','prefix','words','base','input')}|dict(indices=indices,columns=count)
def jobs(name,pack):
    out=W/'jobs'/(name+'.gz')
    log(out,pack)
    assert len(set(r['root']for r in pack))==len(pack)
    summary=dict(sha=digest(out),roots=len(pack),arms=sum(len(t['indices'])for t in pack),ticks=sum(len(t['indices'])*t['columns']for t in pack))
    pin(name.upper()+'JOB',summary,[out,E/'tickets_f10.py',E/'menus_f10.py',D/'DESIGN.json'])
    print(name,summary,flush=True)
def extract(stage):
    verify('DESIGN')
    start=tick('input'+stage,True);data=select(stage)
    counts=Counter();valid=[];allcases=[];short=[]
    pool=defaultdict(list);seen=set()
    with closing(Flow())as pipe:
        for i,r in enumerate(data):
            src=get(W/'collect'/(r['id']+'.gz'));assert src['r']==r
            pipe.clear();raw=src['menus']
            choices=[s for s in raw if len(s['words'])>=2]
            if stage=='fixed'and choices:
                off=(len(choices)//2)if int(sig(['middle',r['id']])[:8],16)%2 else 0
                choices=[choices[off]]
            for u in choices:
                t=time.perf_counter_ns();q=u['q'];b=q['board']
                at=q['step'];key=r['id']+'_'+str(at)
                assert len(u['cols'])==2 and len(set(map(tuple,u['words'])))==len(u['words'])
                base=sig(b)
                group=(r['donor'],base,sig(u['words']))
                if group in seen:counts['dup']+=1;continue
                seen.add(group)
                pack,ns=compute(pipe,u['cols']);method=methods(u,pack)
                obj=make(q,u['words'],u['known'],u['cols'],pack)
                ids=range(len(u['words']));prices=roll(pack,ids)
                full='full'if len(prices)==len(ids)else 'none'if not prices else 'partial'
                reveal=any(a in u['barriers']for a in u['words'])
                growth=any(c['card_type']=='Power'for c in b['hand'])
                flag=int(len(set(method.values()))>1)*4+int(reveal)+int(growth)+int(bool(b['potions']))
                item=dict(root=key,case=r['id'],step=at,words=u['words'],prefix=u['prefix'],base=base,input=sig(obj),
                     donor=r['donor'],cell=r['cell'],methods=method,turn=b['turn'],n=len(u['words']),support=full,
                     multiple=int(sum(a['hp']>0 for a in b['enemies'])>1),reveal=int(reveal),growth=int(growth),
                     potion=int(bool(b['potions'])),flag=flag,cost=ns,stage=stage,frontier=[])
                item['wall']=time.perf_counter_ns()-t
                log(W/'features'/(key+'.gz'),obj)
                allcases.append(item)
                if r['cell']in CELLS:pool[r['cell']].append(item)
                else:short.append(item)
            if i%25==0:print(stage,i,len(allcases),flush=True);tick('input'+stage)
        counts.update(dict(calls=pipe.calls,hits=pipe.hits,miss=pipe.n,ns=pipe.ns,cold=pipe.cold))
    ordered=lambda g:sorted(g,key=lambda r:sig(['draw10',r['root']]))
    allhard=ordered([c for v in pool.values()for c in v])
    if stage=='train':
        first=allhard[:512]
        for v in first:v['selection']='uniform'
        rest=sorted(allhard[len(first):],key=lambda x:-x['flag'])[:512]
        for v in rest:v['selection']='targeted'
        valid=ordered(first+rest)
    elif stage=='dev':
        first=[t for g in pool.values()for t in ordered(g)[:12]]
        valid=ordered(first+[x for x in allhard if x not in first][:96-len(first)])
        log(W/'short.gz',short)
    else:valid=allhard
    for r in valid:
        m=r['methods'];ix=list(range(r['n']))
        selected=[m['Plan']]
        if len(ix)<=3:selected=ix
        else:
            j=next((m[k]for k in ('Direct','Fast','Joint')if m[k]!=m['Plan']),None)
            if j!=None:selected.append(j)
            other=sorted((i for i in ix if i not in selected),key=lambda i:sig(['explore',r['root'],i]))
            r['randomCount']=3-len(selected);r['pool']=len(other)
            selected.extend(other[:3-len(selected)])
        r['measured']=selected
    log(W/(stage+'.gz'),valid);log(W/('all'+stage+'.gz'),allcases)
    if stage in ('dev','train'):
        pack=[request(v,v['measured'],4)for v in valid];jobs(stage,pack)
        if stage=='dev':jobs('noise',sorted(pack,key=lambda x:sig(['noise',x['root']]))[:24])
    print(len(valid),Counter(x['cell']for x in valid),Counter(x['support']for x in valid),len(set(v['donor']for v in valid)))
    log(H/('features'+stage+'.json'),dict(start=start,end=tick('input'+stage),count=counts,eligible=len(allcases)))
if __name__=='__main__':extract(*sys.argv[1:])
