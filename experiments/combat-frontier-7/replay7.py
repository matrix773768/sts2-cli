"""Offline standalone fixed-fight runner for the sealed engine.
A later invocation always needs a fresh non-reserved F7_SPACE. The old run is read-only."""
from hub7 import *
from play7 import run1
from f7_projector import launch,version
import speed7
SEA=H.parent/'run01'
PRIOR=W.parent/'combat-frontier-7'
def watch():
    s=state();old.guard(True)
    if not ((PRIOR/'closed.json').exists() and (SEA/'closed.json').exists()):
        assert s['left']>0
    return s
def prepare(tag='replay',rebuild=False):
    assert g and g.lower()!='run01'and not W.exists()and not H.exists()
    start=watch()
    reference=SEA/'clean/cold7'
    p=reference/'pin.json'
    expected=get(p)
    assert digest(reference/'input.json')==expected['input']
    assert digest(reference/'f5.exe')==expected['sha']
    to=H/'build'/tag;to.mkdir(parents=True)
    W.mkdir()
    source=get(reference/'input.json')
    specs=source['inputs']
    if not rebuild:
        shutil.copyfile(reference/'f5.exe',to/'f5.exe')
        shutil.copyfile(p,to/'pin.json')
        shutil.copyfile(reference/'input.json',to/'input.json')
    else:
        root=H6/'build/beta'
        assert digest(root/'input.json')==source['base']
        src=to/'src';created={}
        def emit(key,data):
            target=src/key
            assert src in target.resolve().parents
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('xb')as f:f.write(data)
            created[key]=digest(target)
        for k,h in get(root/'input.json')['inputs'].items():
            f=root/'src'/k;assert digest(f)==h
            emit(k,speed7.patch(k,f.read_bytes()))
        for f in sorted(X.glob('*.rs')):emit('src/bin/'+f.name,f.read_bytes())
        assert created==specs
        args=source['args'].copy();args[-1]=str(src/'Cargo.toml')
        tools=Path(args[0]).parent;folder=H/'build'
        env=dict(os.environ,PATH=str(tools)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(folder/'target'),
            CARGO_HOME=str(folder/'cargo-home'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tools.parent.rglob('*gcc.exe'))))
        log(to/'input.json',dict(inputs=created,args=args,base=source['base']))
        watch()
        with (to/'build.log').open('xb')as f:
            subprocess.run(args,check=True,cwd=to,env=env,stdout=f,stderr=-2)
        shutil.copyfile(folder/'target/release/rep22_act2_1.exe',to/'f5.exe')
        log(to/'pin.json',dict(input=digest(to/'input.json'),sha=digest(to/'f5.exe')))
    return start
def execute(modes,group='scout',method='copy',n='0'):
    assert group in ('scout','tune','hard','dev','locked','f6compat','f6locked')
    assert method in ('rebuild','copy')
    assert group!='locked'or (SEA/'closed.json').is_file()
    assert all(x.isidentifier()for x in modes.split(','))
    first=prepare(rebuild=method=='rebuild')
    source=SEA/(group+'.gz');batch=get(source)
    if int(n):batch=batch[:int(n)]
    params={m:version(m)for m in modes.split(',')}
    assert batch and params
    rows=[]
    with closing(launch('replay'))as engine:
        for r,b in batch:
            watch()
            for name,cfg in params.items():
                item=run1(engine,r,b,name,cfg,W/'battles'/name/(r['id']+'.gz'))
                rows.append(item);print(item,flush=True)
        log(H/'run.json',dict(start=first,finish=watch(),source=digest(source),mode=method,params=params,
            results=rows,identity=engine.identity()))
def seal_run():
    # Only the offline parent can open completed traces. The controller's
    # permanent isolation hook stays enabled until process termination.
    assert g and g!='run01'and W.is_dir()and H.is_dir()
    batch=get(H/'run.json')
    rows=batch['results']
    assert len(rows)==len({(r[0],r[1])for r in rows})==len(list((W/'battles').glob('*/*.gz')))
    for name,m,_,hp,n,edits in rows:
        z=get(W/'battles'/m/(name+'.gz'))
        w=z['result']['world']
        assert not z['offline']and z['case']['id']==name and z['mode']==m
        assert w['settled'][0]['hp']==hp and n==len(w['search_log'])
        assert edits==sum(t.get('f6',{}).get('pick',0)!=0 for t in w['search_log'])
    from archive7 import contents,hashblock,record,put
    for place in (W,H):
        picks=contents(place)
        put(place/'evidence.sha256',hashblock(place,[f for f,_ in picks]))
        record(place/'closed.json',dict(checksum=digest(place/'evidence.sha256'),host=digest(H/'run.json'),
                count=len(rows),files=len(picks),bytes=sum(length for _,length in picks)))
def play(*args):
    assert g and g.lower()!='run01'and not W.exists()and not H.exists()
    subprocess.run([sys.executable,'-B','-X','utf8',str(Path(__file__).resolve()),'worker',*args],cwd=X,check=True)
    seal_run()
if __name__=='__main__':
    if sys.argv[1]=='worker':execute(*sys.argv[2:])
    else:play(*sys.argv[1:])
