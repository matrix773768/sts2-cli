"""Planning. No acceptance seed, panel outcome or donor label enters any candidate function."""
from context25 import *
import reverse25 as rev
from roster25 import gather
def features(pub):
    return [pub[k]for k in ('board','legal','masked')]
def candidate(z,index):
    o=z['options'][index];e=o['end']
    return dict(seq=o['actions'],stop=('win'if e['hp']>0 else 'death')if e.get('terminal')else 'C',end=e,
        prior=z['scores'][index]if 'scores'in z else float(e['hp']),index=index)
def scan(z):
    q=commitment(z)
    pool=[candidate(z,i)for i in range(z['count'])]
    actual=next((c for c in pool if c['seq']==q and z['submission']['committed']),None)
    if not actual:actual=dict(seq=q,stop='lead',end=None,prior=0,index=None)
    return actual,pool
def key(v):return tuple(v['seq']),v['stop']
def shortlist(pool,used,count,goal=False,pure=()):
    left=[q for q in pool if key(q)not in used and q['stop']!='death']
    # Proposals from goal-guided search get an independent resource comparison at their own native endpoint.
    def score(q):
        proof=int(q['stop']=='win')
        projected=rev.nomination(q['end'])[1]if goal else 0
        return (proof,projected+q['prior']*.35 if goal else q['prior'],int(q['index']in pure),-len(q['seq']))
    if not left or not count:return []
    # Protect the first ordinary route in both variants. Spread the other slots
    # over different public outcomes without dropping access to any native action.
    anchor=max(left,key=lambda q:(int(q['stop']=='win'),q['prior'],-len(q['seq'])))
    left.sort(key=score,reverse=True)
    def shape(q):
        b=q['end']
        if b.get('terminal'):return(q['stop'],b['hp'])
        return (q['stop'],b['hp'],len(b['potions']),tuple((e['hp'],e['block'])for e in b['enemies']))
    keep=[anchor];seen={shape(anchor)}
    for diverse in (True,False):
        for q in left:
            if len(keep)>=count:break
            if diverse and shape(q)in seen:continue
            if any(q['end']==k['end']for k in keep):continue
            keep.append(q);seen.add(shape(q))
    return keep
def generate(b,tape,pub,cfg):
    c=dict(cfg,nshare=True,nticks=True)
    if tape:c['tx_force']=tape
    a=cut(b,c);z=head(a)
    assert z['submission']['public']==pub
    return z,dict(cpu=a['policy_ns'],wall=a['wall'],steps=z['stats']['steps'],n=z['count'],actor=a['world']['por']['counts'][0])
def select(allowed,book,cells,n,margin,penalty,noise,lead):
    first=allowed[0];base=book[first];details=[]
    def data(j):
        rows=cells[j][:n]
        if len(rows)!=n or any(v.get('score')is None for v in rows):return None
        return [v['score'][1]-penalty*v['drink']-4*int(v.get('win')is False)for v in rows]
    p=data(first)
    if p is None:return first,[dict(reason='parent unresolved')]
    pick=first;gain=margin
    for j in allowed[1:]:
        q=data(j)
        if q is None:details.append(dict(j=j,reason='unresolved'));continue
        d=[u-v for u,v in zip(q,p,strict=True)]
        se=statistics.stdev(d)/math.sqrt(n)if n>1 else 0
        v=statistics.fmean(d)-noise*se
        details.append(dict(j=j,mean=statistics.fmean(d),se=se,discounted=v))
        if v>gain and (base['stop']!='lead'or book[j]['stop']=='win' or v>lead):gain=v;pick=j
    return pick,details
def plan(b,s,param,ref,mode='all',p_cut=None):
    tape=s['force'];pub=s['pub'];t=clock();t0=time.process_time_ns()
    reason,goal=rev.gate(pub,{'options':[]});assert reason=='eligible'
    hist=features(pub)
    stamp=sig(['DL1/visible',b['enc'],b['room'],b['act'],b['floor'],tape,pub])
    kid=(1<<32)+int(sig(['DL1/quote',stamp])[:15],16)
    overhead={'gate':time.process_time_ns()-t0}
    proposal=dict(policy('N768m3'),nlines=24,nwork=3072)
    cfg={'P':eng.P,'Goal':dict(proposal,lethal_goal=goal['goal']),'Blind':proposal}
    if mode=='all':cfg['W']=width()
    else:cfg={k:v for k,v in cfg.items()if k=='P' or (k=='Goal'and mode=='Plan')}
    menus={};cost={};source={}
    for name,c in cfg.items():
        if name=='P' and p_cut is not None:z,bill=p_cut
        else:z,bill=generate(b,tape,pub,c)
        tick=time.process_time_ns();menus[name]=z;cost[name]=bill;source[name]=scan(z)
        overhead[name]=time.process_time_ns()-tick
    tick=time.process_time_ns();pa,pool=source['P'];book=[];index={}
    if 'committed'in s:assert pa['seq']==s['committed']
    def add(q):
        k=key(q)
        if k in index:
            assert book[index[k]]['end']==q['end']
            return index[k]
        index[k]=len(book);book.append(q)
        return len(book)-1
    parent=add(pa);old={key(q)for q in pool}|{key(pa)}
    assert parent==0
    common=[0]+[add(q)for q in shortlist(pool,{key(pa)},param['p']-1)]
    arms={'P':[0],'Eval':common}
    overhead['common']=time.process_time_ns()-tick
    novel={};meta={}
    for name,tag in [('Goal','Plan'),('Blind','Blind')]:
        if name not in menus:continue
        tick=time.process_time_ns();a,x=source[name]
        v=shortlist(x,old,param['extra'],name=='Goal',menus[name].get('nplan',{}).get('pure',[]))
        # Commit up to the next unknown, including its reveal action in its original position.
        for u in menus[name].get('prefixes',[]):
            if len(v)>=param['extra']:break
            if not u.get('prefix')or u.get('event')!='unknown_draw' or u['binding']['kind']!='card':continue
            seq=u['prefix']+[u['reveal_action']]
            if any(q['seq']==seq for q in v) or any(book[j]['seq']==seq for j in common):continue
            v.append(dict(seq=seq,stop='barrier',end=None,prior=0,index=None))
        # Both arms may use remaining ordinary endpoints if no new native route is available.
        taken={key(book[j])for j in common}|{key(q)for q in v}
        v+=shortlist(pool,taken,max(0,param['extra']-len(v)),name=='Goal')
        novel[tag]=[add(q)for q in v]
        overhead[name]+=time.process_time_ns()-tick
        arms[tag]=common+novel[tag]
        meta[tag]=dict(added=len(set(key(j)for j in x)-old),selected_pool=len(v),scope=menus[name].get('nplan',{}).get('scope','off'),
            matches=menus[name].get('nplan',{}).get('pure',[]))
    if 'W'in source:
        w,wpool=source['W'];arms['W']=[add(w)]
        wkeys=set(key(q)for q in wpool)|{key(w)}
        for j in list(index.values()):
            q=book[j];q['in_W']=key(q)in wkeys or any(t.get('event') and t['prefix']+[t['reveal_action']]==q['seq']for t in menus['W'].get('prefixes',[]))
            q['in_P']=key(q)in old or any(t.get('event') and t['prefix']+[t['reveal_action']]==q['seq']for t in menus['P'].get('prefixes',[]));q['same_P_lead']=q['seq'][0]==pa['seq'][0]
            q['same_P_end']=any(u['end']==q['end'] for u in pool)
        if ref:
            tick=time.process_time_ns();rivals=shortlist(wpool,set(index),param['extra']+1)
            arms['Ref']=list(dict.fromkeys([j for tags in arms.values()for j in tags]+[add(q)for q in rivals]))
            overhead['ref']=time.process_time_ns()-tick
    n=param['k'];m=param['kr']if ref else n
    lab.pc=dict(eng.P);nd.primed()
    cells=[[]for _ in book]
    host=time.process_time_ns()-t0
    needed=set(j for label,order in arms.items() if label not in ('P','W')for j in order)
    for h in range(m):
        for j in sorted(needed):
            q=book[j];e=q['end']
            row=dr.one(b,tape,hist,kid,stamp,h,j,q['seq'],sig(e)if q['stop']=='C'else None)
            if 'score'in row and len(row['score'])!=2:
                assert row['status'] in ('DeepLimit','Truncated')
                row['incomplete']=row.pop('score')
            if 'score'in row:
                end=row['leaves'][-1] if row['leaves']else None
                endpots=len(end['potions'])if end else len(pub['board']['potions'])
                row['drink']=max(0,len(pub['board']['potions'])-endpots)
                if row.get('potions')is not None:row['drink']=max(row['drink'],row['potions'])
            cells[j].append(row)
    answer={};times={}
    for label,order in arms.items():
        start=time.process_time_ns()
        count=m if label=='Ref'else n
        if label in ('P','W'):j=order[0];diag=[]
        else:
            j,diag=select(order,book,cells,count,param['margin'],param['potion'],param['noise'],param['lead'])
        q=book[j]
        answer[label]=dict(j=j,seq=q['seq'],stop=q['stop'],scores=diag,order=order)
        core=['W']if label=='W'else ['P']+({'Blind':['Blind'],'Plan':['Goal'],'Ref':['Goal','Blind','W']}.get(label,[]))
        sidecpu=0 if label in ('P','W')else sum(r['paid']for u in order for r in cells[u][:count])
        extra=0 if label in ('P','W')else overhead['gate']+overhead['common']+sum(overhead[v]for v in core)+(overhead['ref']if label=='Ref'else 0)
        times[label]=dict(propose=sum(cost[v]['cpu']for v in core),evaluate=sidecpu,extra=extra,final=time.process_time_ns()-start)
    return dict(pub=pub,force=tape,stamp=stamp,kid=kid,goal=goal,arms=answer,book=book,cells=cells,novel=novel,meta=meta,
        cost=cost,times=times,wall=clock()-t,host=host,menus=menus,ref=ref)
def init(folder,slots):
    global directory,protocol,roots
    directory=folder;protocol=read(folder/'start.json');roots=read(DL/protocol['roster'])
    initialize(folder,slots)
def work(job):
    m,x,rows=job;source=xp.getdata(x);out=[]
    for i,r in rows:
        ensure();b=bound(r,source,x);s=roots[i]
        assert s['row']==r
        f=directory/'plan'/f'{i}.gz'
        if f.exists():
            record=read(f);assert record['source']==sig(s) and record['lock']==fh(directory/'start.json')
            v=record['receipt']
        else:
            v=plan(b,s,protocol['param'],i in protocol['ref'])
            emit(f,dict(source=sig(s),lock=fh(directory/'start.json'),receipt=v))
        out.append([i,dict(h=fh(f),m=m,arms={k:q['seq']for k,q in v['arms'].items()},timing=v['times'])])
    return publish(directory,job,out)
DEFAULT=dict(k=12,kr=24,p=4,extra=3,margin=.5,lead=1.5,potion=1.,noise=1.1)
def run(tag,build,roster,n,ref,workers):
    roots=read(DL/roster)[:int(n)]
    refs=sorted(range(len(roots)),key=lambda i:sig(['ref25',roots[i]['row']['entry_key']]))[:int(ref)]
    dev=roster.startswith('dev')
    param=DEFAULT if dev else read(DL/'lock.json')['param']
    if not dev:
        frozen=read(DL/'lock.json')
        assert sig(roots)==frozen['roots']and refs==frozen['ref'] and frozen['build']==build
    p=spec(tag,build,dict(roster=roster,root_hash=sig(roots),ref=refs,param=param,dev=dev,code=fh(Path(__file__))))
    launch(p,work,jobs_for([s['row']for s in roots]),int(workers),init)
    rows=gather(p)
    data=[z for i,z in rows]
    assert len(rows)==len(roots)
    emit(p/'frozen.gz',data)
    print('plans',len(data),sum(q['arms']['P']!=q['arms']['Plan']for q in data),sum(q['arms']['Eval']!=q['arms']['Plan']for q in data))
if __name__=='__main__':run(*sys.argv[1:])
