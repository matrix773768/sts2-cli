"""Suffix proposals: stop after the requested real turn. No HP or terminal value is used."""
from policy_run import *
import textwrap
AUX='gshort'
def shortfn():
    s=textwrap.dedent(inspect.getsource(live.Host.native))
    s=s[:s.index("    ent,=w['ov_fights']")]
    s=s.replace("w,r=self.lab.run","q.update(resalt_at=self.physical[0],resalt_key=self.physical[1])\n    w,r=self.lab.run")
    s+='''    assert w['status'] in ('ProposalReturned','BattleVictory','Boss1Clear','Boss2Clear','Death')
    return dict(status=w['status'],tape=w['tape'],root=sha(orjson.dumps(w['depth']['root'])),
                log=[(v['step'],v['turn'],None,None,v.get('look10',{})) for v in w['search_log']])
'''
    env=dict(vars(live),sha=port.sha)
    exec(s,env)
    return env['native']
class Mini(port.Host):native=shortfn()
def proposal8(h,r,query):
    at=query['step'];options=query['options'];base=options[query['anchor']][0]
    t0=time.perf_counter_ns();cpu=port.clock()
    root=port.base(r,h.probe)
    paths=[];prefix=None;public=None;menu=None
    cfg=be.ten.get('freeze.json')['cfg']
    for idx in query['refs']:
        word=options[idx][0]
        rule=dict(mode='reprice'if word!=base else 'off',short_turn=query['turn'],at=at,anchor=base,word=word)
        settings=dict(cfg,look=dict(cfg['look'],resource=rule))
        h.physical=at,query['key']
        try:x=h.native(root['prefix'],dict(h.cfg,**settings))
        finally:h.physical=None
        current=strip(point(x,at))
        relay.closefloat(current['options'],options)
        assert current['salt']==query['salt']and current['best']==query['anchor']
        if prefix is None:prefix=x['tape'][:at];public=x['root'];menu=current
        assert public==x['root']and menu==current
        assert x['tape'][:at+len(word)]==prefix+word
        stop=next((z[0]for z in x['log']if z[0]>at and z[1]>query['turn']),len(x['tape']))
        assert stop>=at+len(word)
        paths.append(dict(idx=idx,tail=x['tape'][at+len(word):stop],receipt=x))
    return dict(query=query,prefix=prefix,paths=paths,public=public,prior=menu,cpu=port.clock()-cpu,wall=time.perf_counter_ns()-t0)
def worker8():
    start()
    with closing(Mini(AUX,math=False))as h:
        relay.send(dict(boot=binary(AUX)))
        for line in sys.stdin.buffer:
            r,q=orjson.loads(line)
            guard()
            relay.send(proposal8(h,r,q))
class Quick(Links):
    def __init__(self):
        self.p=subprocess.Popen([sys.executable,'-u','-B',__file__,'worker'],stdin=-1,stdout=-1)
        assert self.receive()['boot']==binary(AUX)
        import poextra
        old=poextra.Quotes.respond
        def fetch(owner,raw):
            q=raw.get('por_keys',{}).get('look10',{})
            if q.get('comparison'):return self.reply(q)
            return old(owner,raw)
        poextra.Quotes.respond=fetch
def prove(n):
    start();notes=[]
    seen={}
    with closing(Mini(AUX,math=False))as h:
        for j,r in enumerate(dev()[:n]):
            for label,modes in [('r7all',['own']),('r8',['own','shared','plain','pool','flat'])]:
                for arm in modes:
                    path=f'{label}/{arm}-{j}.gz'
                    if not(OUT/path).exists():continue
                    for item in data(path)['probes']:
                        q=item['query'];key=hashlib.sha256(orjson.dumps([r,q],option=orjson.OPT_SORT_KEYS)).hexdigest()
                        k=f'brief/{key}.gz'
                        if key not in seen:
                            if not (OUT/k).exists():put(k,proposal8(h,r,q))
                            seen[key]=data(k)
                        u=seen[key]
                        assert u['prefix']==item['prefix']and u['prior']==item['prior']
                        for x,y in zip(u['paths'],item['paths'],strict=True):
                            assert x['idx']==y['idx']and x['tail']==y['tail']
                            a=x['receipt'];b=y['receipt']
                            assert a['tape']==b['tape'][:len(a['tape'])]
                            for off,t,_,_,p in a['log']:
                                assert point(b,off)==p
                        notes.append(dict(j=j,version=label,arm=arm,step=q['step'],calls=len(u['paths']),key=key,
                            prior=item['wall'],wall=u['wall'],cpu=u['cpu'],early=sum(x['receipt']['status']=='ProposalReturned'for x in u['paths'])))
            print(j,len(notes),len(seen),flush=True)
    assert all(r['calls']==r['early']or r['early']<=r['calls']for r in notes)
    if n==47:
        assert len(list((OUT/'r8').glob('*.gz')))==235
        save(DOC/'BRIEF.csv',notes)
if __name__=='__main__':
    if sys.argv[1]=='worker':worker8()
    elif sys.argv[1]=='prove':prove(int(sys.argv[2]))
    else:raise ValueError()
