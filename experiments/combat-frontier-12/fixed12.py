"""Lock first choices before assigning any independent prices."""
from runtime12 import *
from fixed11 import same
def pool(group):
    folder='fixed' if group=='fixed'else 'test'
    for f in sorted((old.W/folder).glob('*.gz')):
        x=read(f)
        assert x['r']['split']==('fixed'if group=='fixed'else 'dev')
        yield x
def prepare(group,part='0',stride='1'):
    # Ordinary Plan controls the entire trace. Extra observations are unpriced.
    guard()
    assert group=='fixed' and len(read(W/'confirmed.json')['fixed'])==96
    arms=read(B/'gatebook.json')['fixed']
    jobs=[(x,a.entry(x['r']))for x in pool(group) if x['i']%int(stride)==int(part)]
    init(arms)
    engines={'Plan':None,**{k:a.engines[alias(k)]for k in arms[1:]}}
    for f in sorted((W/'models').glob('*/run.json')):
        engines[f.parent.name]=net.Quotes(ev.load(f.parent.name))
    with closing(connect())as host:
        for x,b in jobs:
            t=x['t'];p=W/f"aligned/{t['root']}.gz"
            if p.exists():continue
            samples.clear();a.start('Adapter')
            y=host.run(b,dict(a.config('Adapter'),f12sim=True,collect12=True),dict(audit_force=t['prefix']))
            z=y['world']['search_log'][0]['f6']
            assert z['pick']==x['arms']['Plan']['pick'] and z['offer']['words']==t['words']
            trials={}
            for c,sim in samples:trials.setdefault(sim['state'],sim)
            checks={}
            for name,eng in engines.items():
                if eng:eng.reset()
                if name=='E12':eng.trials=trials
                checks[name]=same(x,eng)
            save(p,dict(i=x['i'],scores=checks,trials=trials))
            if x['i']%10<int(stride):print('common',part,x['i'],flush=True);guard(False)
        assert not host.identity()['denied']
def capture(group,part='0',stride='1'):
    guard()
    arms=read(B/'gatebook.json')['fixed']
    if group=='fixed':
        freeze=read(W/'confirmed.json')
        assert len(freeze['fixed'])==96
        assert len(list((W/'aligned').glob('*.gz')))==96
    todo=[]
    for x in pool(group):
        if x['i']%int(stride)!=int(part):continue
        p=W/f"capture/{group}/{x['t']['root']}.gz"
        if p.exists():continue
        todo.append((x,a.entry(x['r']),p))
    init(arms)
    with closing(connect())as host:
        for no,(x,b,dest)in enumerate(todo):
            ref=x['arms']['Plan'];t=x['t']
            records={};domain={}
            for arm in arms:
                m='Adapter'if arm=='Plan'else arm
                ts=time.perf_counter()
                y=play(host,b,m,dict(audit_force=t['prefix']))
                world=y['world'];z=world['search_log'][0]
                assert z['step']==t['step']and z['f6']['offer']['words']==t['words']
                f=z['f6'];decision=f['result7'];pick=f['pick']
                assert world['tape'][:t['step']+len(f['commit'])]==t['prefix']+f['commit']
                assert f['commit']==t['words'][pick]
                if arm in ('Plan','F11KB'):
                    hist=x['arms']['Plan'if arm=='Plan'else 'KB']
                    assert pick==hist['pick']
                # The unmodified C1 trial keys, aggregation and old Plan menu are reused.
                assert decision['steps'][0]['job']==ref['log']['f6']['result7']['steps'][0]['job']
                records[arm]=dict(pick=pick,stage=decision,seconds=time.perf_counter()-ts)
                if arm=='E12':
                    domain={u['state']:u['sim']for u in y['updates']if u['sim']}
            save(dest,dict(i=x['i'],root=t['root'],records=records,trials=domain))
            if no%4==0:print(group,part,no,x['i'],[v['pick']for v in records.values()],flush=True);guard(False)
        assert not host.identity()['denied']
def compare(group):
    guard()
    arms=read(B/'gatebook.json')['fixed']
    init(arms)
    engines={'Plan':None,**{k:a.engines[alias(k)]for k in arms[1:]}}
    for d in sorted((W/'models').glob('*/run.json')):
        if d.parent.name.split('_')[0] in engines and d.parent.name.endswith('_120_full'):continue
        engines[d.parent.name]=net.Quotes(ev.load(d.parent.name))
    engines['masked']=net.Quotes(ev.load(),True)
    out=[]
    for x in pool(group):
        t=x['t'];root=t['root'];picked=read(W/f'capture/{group}/{root}.gz')
        ref=x['arms']['Plan'];base=ref['pick']
        frozen={}
        for k,en in engines.items():
            if en:en.reset()
            if k=='E12':en.trials=picked['trials']
            z=same(x,en)
            if group=='fixed' and k in arms:
                prior=read(W/f'aligned/{root}.gz')['scores'][k]
                assert all(q==p or abs(q-p)<.0002 for q,p in zip(z['c'],prior['c'],strict=True))
            if k in arms:
                oldc=picked['records'][k]['stage']['steps'][0]['values']
                assert all(q==p or abs(q-p)<.0002 for q,p in zip(z['c'],oldc,strict=True)),(root,k,oldc,z['c'])
            frozen[k]=z
        z=frozen['Plan']['values']
        alt=[j for j in range(len(z))if j!=base]
        close=min([j for j in alt if z[j]!=None],key=lambda j:abs(z[j]-z[base]),default=alt[0])
        rnd=min(alt,key=lambda j:sig([root,j,12021]))
        selected={k:v['pick'] for k,v in picked['records'].items()}
        chosen=list(dict.fromkeys([*selected.values(),close,rnd]))
        out.append(dict(root=root,id=x['r']['id'],cell=x['r']['cell'],donor=x['r']['donor'],i=x['i'],prefix=t['prefix'],
            words=[t['words'][j]for j in chosen],actions=chosen,nearest=close,random=rnd,picks=selected,same=frozen,cols=16))
    out.sort(key=lambda x:x['i'])
    print(len(out),sum(len(x['actions'])for x in out),{k:sum(x['picks'][k]!=x['picks']['Plan']for x in out)for k in arms},flush=True)
    save(W/f'common/{group}.gz',out)
    if group=='fixed':
        assert [x['i']for x in out]==list(range(96))
        ro=[{k:y for k,y in x.items()if k!='same'}for x in out]
        save(W/'tasks/fixed.json',ro)
        save(W/'tasks/dense.json',[dict(x,cols=32)for x in ro[:8]])
        lock('choices',dict(confirm=digest(W/'confirmed.json'),files=[digest(W/f'tasks/{label}.json') for label in ('fixed','dense')]))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
