"""One real decision, followed by independent legal conditional branches. No play past a committed reveal.
Use the same native entry, candidate binding, P policy, actor-free exchange and C weights as DEEP-1.
Clock child plus host CPU, counting every side reset, quote and C leaf. Keep physical validation separate.
"""
from nchance import *
from deep_roster import DEEPER
import deepplan,math,inspect
def setup(path,slots,mask):
    global current
    current=path;faulthandler.enable()
    boot(path,slots,mask)
    deepnative.PARENT=dict(P)
    deepnative.co_bridge=inspect.getclosurevars(lab.ww.lab.bridge.run).nonlocals['old']
    deepnative.primed();deepnative.setup_side()
    assert Path(deepnative.side.exe).resolve()==Path(lab.live.nv.LAB.bridge.exe).resolve()
    put(path/'ready'/str(lab.slot),dict(at=now(),pid=os.getpid()))
def cpu():
    a=lab.live.arena
    child=deepnative.side.proc
    return a.cpu()+(a.own_account(child._handle)[0]if child is not None else 0)
def clocked(b,tape,tag,rival=None):
    cfg=dict(policy(tag),nticks=True)
    if tape:cfg['tx_force']=tape
    a=cut(b,cfg);decision=compact(a);z=head(a)
    expense=decision['bill']
    chosen=decision['chosen']
    extra=None
    if rival is not None:
        spec=rival['witness'];idx=spec['index'];entry=decision['outcomes'][idx]
        assert entry[:4]==[rival['path'],'C',spec['score'],spec['hp']]
        extra=sig(z['options'][idx]['end'])
    evidence=None if chosen is None else sig(z['options'][chosen]['end'])
    return dict(paid=expense['strategy'],wall=expense['wall'],proposal=expense['proposal'],c=expense['crows'],
                steps=z['stats']['steps'],choice=planned(decision),digest=essentials(decision),
                position=decision['position'],end=evidence,index=chosen,extra=extra)
def coord(stamp,h):return int(sig(['night/D2/planning/v1',stamp,h])[:15],16)
def canonical(s):
    # No full seed, evaluation random key, weight, teacher answer, donor ID or future observation in this identity.
    q=s['row']
    return sig(['night/D2/public/v1',q['cell'],q['enc'],s['force'],s['pub']])
def one(b,tape,history,kid,st,h,id0,path,end):
    physical=coord(st,h)
    start=clock();tick=cpu()
    w=deepnative.one_cell(b,tape,path,physical,kid,2,32)
    w['shift']=len(b['prefix'])
    obs=w['depth']['root'];trunk=w['status'];at=len(tape)
    if trunk=='ConditionalPublicMismatch':
        return dict(j=id0,h=h,key=physical,status=trunk,paid=cpu()-tick,wall=clock()-start,charge={})
    assert obs[:3]==history and w['tape'][:at+len(path)]==(tape+path)[:len(w['tape'])]
    res=deepnative.check_cell(w,tape+path,at,kid,obs,2)
    assert res is not None
    row,ends=res;leaf=[];values=[]
    if ends is not None:
        if end is not None:assert ends and sig(ends[0])==end
        for board in ends:
            assert board['phase']=='PlayerTurnStart'
            model=lab.live.nv.LAB.lanes[deepplan.lane(b)]
            _,r=model.score(dict(c_menu=[dict(end=board)],deck=obs[3]))
            values.append(float(r[0]));leaf.append(board)
        if 'hp'in row:values+=[row['hp']]*(2-len(values))
        assert len(values)==2 and all(math.isfinite(x)for x in values)
    cost=cpu()-tick;wall=clock()-start
    assert cost>=0
    branches=[]
    for note in w['search_log']:
        t=note['step'];seq=w['depth']['obs'][:t-at+1];rel=w['tape'][at:t]
        branches.append([sig([seq,rel]),deepnative.path(note,w)])
    row.update(j=id0,h=h,key=physical,paid=cost,wall=wall,score=values,leaves=leaf,info=branches,deck=obs[3])
    return row
def observe(job):
    i,s,fast,obs_n=job;checktime(900);at=clock()
    b,tape=restore(s['row'])
    assert tape==s['force']
    order0=order(['P','W',fast],i)
    alternative=s['paths']['draw']if s['paths']['draw']['witness']['kind']=='C'else None
    refs={tag:clocked(b,tape,tag,alternative if tag=='P'else None)for tag in order0}
    for tag,v in refs.items():
        assert v['position']==sig(s['pub'])
        assert v['choice']==s['paths'][tag if tag=='P'else'W']['path']
        assert v['index']==s['paths'][tag if tag=='P'else'W']['witness']['index']
    assert refs['W']['digest']==refs[fast]['digest']
    lab.pc=dict(P);deepnative.primed()
    # P paths and draws are evaluated only at legal stop points. Width may have chosen to reveal on its own.
    options={'P':refs['P']['choice'],'draw':s['paths']['draw']['path']}
    if s['paths']['W']['witness']['kind']=='C' and s['w_access']:options['W']=refs['W']['choice']
    initial={};variants=[]
    for v,q in options.items():
        j=next((u for u,(p,_)in enumerate(variants)if p==q),None)
        if j is not None:initial[v]=j;continue
        initial[v]=len(variants)
        variants.append((q,refs['P']['extra'] if v=='draw'else refs[v]['end']))
    stamp=canonical(s);kid=(1<<32)+int(sig(['night/D2/quotes/v1',stamp])[:15],16)
    history=[s['pub'][k]for k in ('board','legal','masked')]
    rows=[]
    for h in range(obs_n):
        for idx in order(list(range(len(variants))),i+h):
            path,end=variants[idx]
            r=one(b,tape,history,kid,stamp,h,idx,path,end)
            rows.append(r)
    m=dict(ref=sig(s),identity=stamp,kid=kid,n=obs_n,points=initial,options=variants,order=order0,base=refs,rows=rows,
             at=now(),depth=2,tag=i,elapsed=clock()-at,engine=deepplan.lane(b))
    costs=Counter()
    for k,v in refs.items():costs[k]+=v['paid']
    for x in rows:costs['continuation']+=x['paid']
    name=f'matrix/{i}.gz'
    return [i,name,put(current/name,m),len(rows),sum(len(x.get('score',[]))==2 for x in rows),costs]
def run(tag,workers='10',build='n12'):
    if workers=='cprobe':
        import c_probe
        return c_probe.run(tag,build)
    if workers=='verify':
        import deep_prove
        return deep_prove.run(tag)
    assert tag.isalnum()
    book=DEEPER/(tag+'-roster.json');dec=read(book)
    pool=CH/'frozen'/f'plans_{tag}.gz';assert fh(pool)==dec['roster']
    specs=read(pool);f=DEEPER/tag
    assert 0<int(workers)<=12
    assert len({canonical(x)for x in specs})==len(specs)
    assert not (CH/tag).exists()
    prepare(f,build,'D2 development: first legal reveal or C rival versus committed C; no independent population claim')
    names=[H/'deeper.py',H/'nchance.py',H/'deep_roster.py',Path(deepnative.__file__),Path(deepplan.__file__)]
    spec=put(f/'config.json',dict(definitions=fh(book),engine=binary(build),code={s.name:fh(s)for s in names},
              P=P,W=WIDTH,workers=int(workers),grade='conditional search with separate physical checks'))
    jobs=[(i,s,dec['reference'],dec['k'])for i,s in enumerate(specs)]
    rows,bill=parallel(f,int(workers),0,setup,observe,jobs,900)
    c=Counter()
    for r in rows:c.update(r[5])
    m=put(f/'done.gz',dict(files=sorted(rows),bill=bill,prices=c,config=spec,at=now()))
    print(tag,len(specs),sum(r[3]for r in rows),sum(r[4]for r in rows),c,bill,m)
