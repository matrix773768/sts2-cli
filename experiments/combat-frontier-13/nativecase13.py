"""Rare start boundaries from exactly the archived native rules crate. No old build writes."""
from base13 import *
def draw():
    guard(90000000)
    home=D/'hand-build';d=read(home/'lock.json')
    for rel,h in d['after'].items():assert digest(home/'rules'/rel)==h
    tool=Path(d['args'][0]).parent;ld=next(tool.parent.rglob('*gcc.exe'))
    libs=list((home/'target/release/build').glob('**/*.rlib'))
    lib,=[p for p in libs if p.name.startswith('libsts2_core-')]
    files=[*libs,*(home/'target/release/build').glob('**/*.dll')]
    p=W/'native'/str(time.time_ns());p.mkdir(parents=True)
    exe=p/'boundary.exe'
    cmd=[str(tool/'rustc.exe'),'--edition=2021','-C','panic=abort','-C','opt-level=1','-C','linker='+str(ld),
        '--extern','sts2_core='+str(lib),str(E/'boundary13.rs'),'-o',str(exe)]
    for dep in sorted({z.parent for z in files}):cmd.extend(['-L','dependency='+str(dep)])
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],TMP=str(p),TEMP=str(p))
    r=subprocess.run(cmd,cwd=p,env=env,capture_output=True)
    save(p/'build.json',dict(argv=cmd,returncode=r.returncode,errors=r.stderr.decode(errors='replace'),crate=digest(lib),src=digest(E/'boundary13.rs')))
    print(r.stderr.decode(errors='replace')[-1300:]);r.check_returncode()
    text=subprocess.check_output([str(exe)],cwd=p,env=env)
    print(text)
    freeze('live_clock',sha=digest(exe),output=text.decode(),command=cmd,source=digest(E/'boundary13.rs'))
def census():
    from cache13 import batches
    res={}
    for tag in ('pilot','train','tune','report'):
        ct=Counter()
        for c,u,k,i,b,y in batches(tag):
            p=dict(b['powers'])
            ct.update(rows=1,NoDraw=int('NoDraw'in p),MindRot=int(p.get('MindRot',0)>=5),
                      bottom=int(bool(b['bottom'])),full=int(len(b['hand'])>=10))
        print(tag,ct,flush=True);res[tag]=ct
    freeze('clockcheck',observations=res)

def correct():
    # Preserve the exact pre-fix programs and prove the diff is inactive in all exposures.
    import auditdraw13,deal13 as dl
    from cache13 import batches
    x=stage('clockcheck')['observations'];assert not any(v['NoDraw'] for v in x.values())
    assert 'no_draw_flag Advanced [1, 2, 3, 4, 5]'in stage('live_clock')['output']
    old=stage('arrival')['updates']
    for n in ('auditdraw13.py','deal13.py'):
        buf=(E/n).read_bytes()
        if n=='deal13.py':buf=buf.replace(b'    # Natural opening draw bypasses the card-effect NoDraw flag.',b"    if p.get('NoDraw',0)>0:count=0")
        else:buf=buf.replace(b"('no_draw',0,0,0,4,1,[['MindRot',5]])",b"('no_draw',0,0,0,4,1,[['NoDraw',1]])")
        assert sha(buf)==old[n]
        put(W/'before_clock'/n,buf)
    sample=next(batches('pilot'))[-2]
    fixture=dict(sample,turn=3,round=3,hand=[],top=[],bottom=[],play=[],exhaust=[],discard=[],relics=[],
        bag=[[dict(sample['discard'][0],kind='Card',enchantments=[]),7]])
    c,z,(why,f,p,n)=dl.single(dict(fixture,powers=[['NoDraw',1]]))
    assert why=='ok'and n==5
    c,z,(why,f,p,n)=dl.single(dict(fixture,powers=[['MindRot',5]]))
    assert why=='ok'and not f and not p and n==0
    tests=auditdraw13.exact();assert tests==stage('drawB')['exact']
    total=0;seen=0
    for i,r,t in read(H.parents[1]/'combat-frontier-11/first/fixed.gz'):
        a=read(ROOT/f"combat-frontier-11/fixed/{t['root']}.gz")
        for job,msg in a['old']:
            for col in msg['columns']:
                for v in col:
                    if v.get('bound')is not None:
                        total+=1;seen+=int('NoDraw'in dict(v['bound']['powers']))
    assert not seen
    print(tests,total,seen)
    freeze('clock_fix',exposure=x,prior=old,revision=code('deal13.py','auditdraw13.py','nativecase13.py'),
        fixed_leaves=total,fixed_exposure=seen,exact=tests,models=digest(W/'models.json'),
        reason='Native hand draw ignores card effect veto. At natural C it is cleared. Zero exposures in training, selection, internal report and frozen fixed menu. No labels consulted.')
