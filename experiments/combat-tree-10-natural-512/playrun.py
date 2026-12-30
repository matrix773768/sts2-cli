"""Whole-game bridge. Each process owns exactly one controller. No historical tapes."""
from corerun import *
import multiprocessing as mp
from contextlib import contextmanager

def relay(name='relay1'):
    f=OUT/'build'/name
    p=read(f/'pin.json')
    assert digest(f/'input.json')==p['input']
    exe=LOG.parent/p['binary']['path']
    assert digest(exe)==p['binary']['sha256']
    return exe

def recover(live,probe,seed,msg):
    q=msg['start'];n=q['step'];seq=q['prefix']
    shot=q['snapshot'];name,room,stage=q['enc']
    assert n==len(seq)==shot['step']and (name,room,q['floor'])==(shot['enc'],shot['room'],shot['floor'])
    assert shot['entry']['act']==q['act']
    b=dict(seed=seed,act=q['act'],floor=q['floor'],enc=name,room=room,boss=stage,
         public=shot['entry'],entry=q['hp'],prefix=seq,idx=msg['index'],
         expected=dict(floor=q['floor'],enc=name,room=room,boss=stage,before=q['before']),
         hash=sha(raw([seed,seq])))
    f,=probe(seed=seed,prefix=seq,init=True)
    assert f['enc'][:2]==[name,room] and f['deck']==b['public']['deck'] and f['board']['hp']==q['hp']
    # Verify.original accepts newly fixed combat prefixes. Origin within this experiment is natural.
    return dict(prefix=b,frame=f,public=live.pv.g.sha(live.pv.g.raw(f)),new_origin='fixed',natural=True)

def fights(conn,arm):
    try:
        import controller10
        live=controller10.live
        live.pv.ac.OUT=live.pv.h.OUT=OUT
        live.p.guard=guard
        import run8
        run8.OUT=OUT;run8.guard=guard
        with ExitStack()as stack:
            probe=stack.enter_context(closing(live.pv.g.Probe('g3')))
            if arm=='T':play=stack.enter_context(controller10.controller(livework()))
            else:
                assert arm=='P'
                base=stack.enter_context(closing(live.Host('original',False)))
                assert base.cfg['cap']==192
                play=base.original
            # Tape-only native reader supplies an observation binding for comparison to the outer runtime.
            reader=stack.enter_context(closing(run8.Host('dune1')))
            assert digest(reader.exe)==old.get('freeze.json')['sha']
            conn.send(dict(ready=True,arm=arm))
            while True:
                msg=conn.recv()
                if msg is None:break
                root=recover(live,probe,msg['seed'],msg)
                try:x=play(root)
                except live.Unsupported as exc:
                    conn.send(dict(gap='TREE10 unsupported',detail=exc.args[0]));continue
                assert x['arm']==arm and x['proof'] and x['tape'] and x['projection'][0]==root['public']
                replay=reader.ask(**live.hdr(root['prefix']),tape=x['tape'])
                assert 'gap'not in replay,(root['prefix']['enc'],str(replay.get('gap'))[:150])
                assert [r['a']for r in replay['rows']]==x['tape']
                assert [sum(max(0,i-j)for i,j in r['paid'])for r in replay['rows']]==x['fees']
                assert replay['hp']==x['settled'] and replay['drinks']==x['drink']
                conn.send(dict(result=x,keys=[r['k']for r in replay['rows']],public=root['public'],entry=root['prefix']['entry']))
    except Exception:
        conn.send(dict(error=traceback.format_exc()))
    finally:conn.close()

@contextmanager
def combat(arm):
    ctx=mp.get_context('spawn')
    p,c=ctx.Pipe()
    child=ctx.Process(target=fights,args=(c,arm))
    child.start();c.close()
    try:
        hello=p.recv()
        if not hello.get('ready'):raise RuntimeError(hello)
        yield p
    finally:
        try:p.send(None)
        except (BrokenPipeError,EOFError,OSError):pass
        p.close();child.join()
        assert child.exitcode==0

@contextmanager
def outer():
    sys.path.insert(1,str(ROOT/'engine'))
    from OuterRoute import session as session
    work=livework();work.mkdir(parents=True)
    session._start(get_config(),work)
    assert session.lab.bridge.proc is None and digest(session.lab.bridge.exe)==session.BINARY_HASH
    session.lab.bridge.exe=relay()
    try:yield session
    finally:session.lab.close()

def validate(w,fi,valid):
    assert w['steps']==len(w['tape']) and len(fi)==len(w['ov_fights'])
    if valid:assert len(fi)==len(w['settled'])
    for j,s in enumerate(w['settled']):
        b=fi[j];t=b['result'];e=w['ov_fights'][j];n=b['offset']
        assert n==e['step']==s['entry_step']and e['enc']==s['enc']
        assert [v[1]for v in s['actions']]==t['tape']==w['tape'][n:n+len(t['tape'])]
        assert (s['hp'],s['win'],s['potions'],s['entry'])==(t['settled'],t['won'],t['drink'],b['entry'])
        assert t['paid']==sum(t['fees']) and len(t['fees'])==len(t['tape'])
    if valid:assert (w['status']=='Boss2Clear')==bool(w['act2_milestones']['boss2'])

def runone(ss,conn,seed):
    import carrier8
    tape=[];extra=[];entered=time.perf_counter_ns()
    def act(q):
        if q['prefix']is not None:
            assert q['step']==len(q['prefix'])
            if tape:assert tape[-1]['used']==len(tape[-1]['keys'])
            start=time.perf_counter_ns()
            conn.send(dict(start=q,seed=seed,index=len(tape)))
            y=conn.recv()
            if 'error'in y:raise RuntimeError(y['error'])
            y.update(offset=q['step'],used=0,dispatch_ns=time.perf_counter_ns()-start)
            tape.append(y)
            if 'gap'in y:return -1
        item=tape[-1];j=item['used']
        assert q['step']==item['offset']+j
        assert q['key']==item['keys'][j],(q['step'],q['enc'],j)
        item['used']+=1
        return item['result']['tape'][j]
    x=carrier8.run(ss,seed,act)
    w=x['world']
    assert w['world']==seed and x['status']==w['status']
    if x['valid']:
        assert x['proof']['actual']and x['proof']['outside']and all(z['used']==len(z['keys'])for z in tape)
    else:
        assert x['status']in ('ResearchGap','Truncated'),x['status']
    validate(w,tape,x['valid'])
    x.update(fights=tape,elapsed_ns=time.perf_counter_ns()-entered)
    return x

def slot(phase,arm,i):return f'{phase}/{arm}/{i:04}.gz'
def worker(phase,arm,begin,end,step):
    verify()
    frozen=phase=='paired'
    rows=get('registry.json')['worlds']['paired'if frozen else'trial']
    assert digest(OUT/'registry.json')==get('start.json')['registry']
    token=locked()if frozen else digest(OUT/'start.json')
    assert 0<=begin<end<=len(rows)
    with combat(arm)as c,outer()as s:
        for i in range(begin,end,step):
            guard()
            k=slot(phase,arm,i)
            if (OUT/k).exists():
                assert get(k)['token']==token
                continue
            z=rows[i];issued=f'issued/{phase}/{arm}/{i:04}.json'
            base=dict(phase=phase,arm=arm,i=i,token=token,donor=sha(z['master'].encode())[:16])
            assert not (OUT/issued).exists(),('previous issue needs inspection',issued)
            save(issued,dict(**base,at=now()))
            try:
                x=runone(s,c,z['seed'])
                save(k,orjson.dumps(dict(**base,result=x)))
                info(phase,arm,i,x['status'],len(x['fights']),round(x['elapsed_ns']/1.e9,3))
            except Exception:
                save(f'incidents/{phase}-{arm}-{i:04}-{time.time_ns()}.json',dict(base=base,error=traceback.format_exc()))
                raise
def locked():
    a=get('freeze.json')
    assert a['policy']==FROZEN and a['relay']==digest(relay())
    assert all(digest(HOME/k)==v for k,v in a['code'].items())
    assert a['registry']==digest(OUT/'registry.json')
    return digest(OUT/'freeze.json')
def group(phase,a,b,numP,numT):
    assert 1<=numP+numT<=8
    services=[]
    for m,n in [('T',numT),('P',numP)]:
        for i in range(n):
            if i+a>=b:continue
            log=OUT/'runlogs'/f'{time.time_ns()}-{m}-{i}.log'
            log.parent.mkdir(exist_ok=True,parents=True)
            with log.open('xb')as w:
                child=subprocess.Popen([sys.executable,'-B','-X','utf8','-u',__file__,'worker',phase,m,str(i+a),str(b),str(n)],stdout=w,stderr=-2)
            services.append((child,log))
    errors=[]
    for process,log in services:
        if process.wait()!=0:errors.append(log)
    if errors:
        print(errors[0].read_text('utf8',errors='replace')[-1750:])
        raise RuntimeError([e.name for e in errors])
if __name__=='__main__':
    a,b,*etc=sys.argv[1:]
    if a=='worker':worker(b,etc[0],*map(int,etc[1:]))
    elif a=='group':group(b,*map(int,etc))
