"""First-act intake from the already authorized fresh training cohort, including earlier deaths."""
from sources2 import *
from pedigree2 import PART,PINS
from native2 import Pipe
from concurrent.futures import ThreadPoolExecutor
import subprocess,threading
ORIG=L/'combat-frontier-7/run01/clean/cold7'
OUT=W/'entry-build'
BIN=OUT/'entries.exe'
def build():
    guard(1_600_000_000)
    base=read(ORIG/'input.json')
    assert digest(ORIG/'input.json')==read(ORIG/'pin.json')['input']==digest(H/'build/f8/input.json')
    src=OUT/'src'
    for k,h in base['inputs'].items():
        p=ORIG/'src'/k
        assert digest(p)==h
        body=(E/'entries2.rs' if k=='src/bin/rep4a1.rs'else p).read_bytes()
        if not(src/k).exists():put(src/k,body)
        assert digest(src/k)==sha(body)
    args=base['args'];args[-1]=str(src/'Cargo.toml');tool=Path(args[0]).parent
    assert '--offline' in args and '--locked'in args
    env=dict(os.environ,PATH=str(tool)+os.pathsep+os.environ['PATH'],CARGO_TARGET_DIR=str(OUT/'target'),
        CARGO_HOME=str(OUT/'cargo-home'),CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=str(next(tool.parent.rglob('*gcc.exe'))))
    tic=elapsed()
    path=OUT/f'compile{time.time_ns()}.log'
    with path.open('xb')as fp:r=subprocess.run(args,cwd=OUT,env=env,stdout=fp,stderr=-2)
    if r.returncode:
        print(path.read_text(errors='replace')[-1500:]);r.check_returncode()
    put(BIN,(OUT/'target/release/rep22_act2_1.exe').read_bytes())
    publish(OUT/'lock.json',dict(seconds=elapsed()-tic,sha=digest(BIN),code=digest(E/'entries2.rs'),
        args=args,template=digest(ORIG/'input.json'),stamp=stamp()))
    print(round(elapsed()-tic,3),physical(OUT),stamp())
def donors():
    assert digest(PART)==PINS[PART]and digest(W/'eligible.gz')==read(W/'intake.json')['eligible']
    approved=read(W/'eligible.gz')
    denied=set(approved['pins']['denied_seeds'])
    x=read(PART);fresh=set(x['roles']['fresh'])-denied
    keep={z['seed']:sha(z['master'].encode())for z in x['canon'] if z['seed']in fresh}
    # The train/dev split is the one attached to DATA-1, not a new hash split.
    sys.path.insert(0,str(E.with_name('combat-td-1')))
    from library import split
    pool={s:k for s,k in keep.items()if split(s)=='train'}
    known={int(s):t[0]for s,t in approved['seeds'].items()}
    assert known.items()<=pool.items() and len(set(pool.values()))==len(pool)
    return pool,set(known)
def refs():
    return [i for i,r in enumerate(catalog()) if '/fresh/'in r['path']]
def projected(i,allowed,pipe):
    ref=catalog()[i];s=load(ref)
    assert s['kind']=='fresh'and s['extra']['plan']['sha256']==digest(P/'design/fresh.json')
    b=load(s['extra']['bundle']);result=[]
    expected=set(s['extra']['seeds'])&allowed.keys()
    seen=set()
    for j,r in enumerate(b):
        key=r['seed']
        if key not in allowed:continue
        assert key in expected and key not in seen
        seen.add(key)
        if r.get('verification')!='FULL':
            result.append((key,None));continue
        z=pipe(seed=key,tape=r['tape'])
        assert z['seed']==key
        items=[]
        for o,v in enumerate(z['roots']):
            root=v.pop('board');legal=v.pop('menu');pos=v['start'];room=v['room']
            assert 0<pos<len(r['tape']) and legal and room in ('Elite','Boss')
            assert v['public']['act']==1 and v['public']['ascension']==10
            assert v['public']['floor']==v['floor'] and v['entry']==root['hp']
            assert o<100 and j<100 and i<10000
            t=dict(v,src='fresh-A1',seed=key,donor=allowed[key],ordinal=o,shard=i,
                id=100000000+i*10000+j*100+o,cell='1'+room,receipt=j,master=ref['sha256'],
                prefix=r['tape'][:pos],occurrence=sig([key,pos]),opening=sig([v['public'],root,v['before']]),
                menu=sig(legal))
            items.append(t)
        result.append((key,items))
    result.extend((k,None)for k in sorted(expected-seen))
    return result
def first():
    assert digest(BIN)==read(OUT/'lock.json')['sha']
    pool,seen=donors()
    print('eligible',len(pool),'extra',len(pool)-len(seen))
    with closing(Pipe(BIN))as p:
        x=projected(refs()[0],pool,p)
    print([len(t)if t is not None else -1 for k,t in x])
    small=[t for k,items in x if items for t in items]
    print([(t['cell'],t['boss'],t['start'],t['entry'],t['enc'])for t in small[:8]])
    freeze(W/'first.gz',small)
def run(op,*args):
    guard(600_000_000)
    if op=='build':build()
    elif op=='first':first()
    elif op=='index':index(*args)
    elif op=='test':test(*args)
    elif op=='ordinary':test(*args,domain='ordinary')
    elif op=='o-entry':entry(*args,domain='ordinary')
    elif op=='historical':test(*args,domain='history')
    elif op=='h-entry':entry(*args,domain='history')
    elif op=='entry':entry(*args)
    else:raise ValueError(op)


def index(width='6'):
    assert digest(BIN)==read(OUT/'lock.json')['sha'] and digest(E/'entries2.rs')==read(OUT/'lock.json')['code']
    tic=elapsed();lock=threading.Lock();pr=threading.local();live=[]
    pool,seen=donors()
    eligible=sig(pool)
    freeze(W/'extend.json',dict(driver=digest(BIN),policy=read(W/'plan.json')['plan'],
        universe=eligible,train=len(pool),extra=len(pool)-len(seen),intake=digest(W/'intake.json'),
        sources='fresh-A1 from the identical fresh P0 source, act one via native re-execution, FULL only',
        sampling='unseen first then entry rank, stable within donor and alternating Elite and Boss'))
    layers=defaultdict(lambda:defaultdict(list));data={};known=set();rows=[];unresolved=[];count=Counter()
    def worker(i):
        if not hasattr(pr,'pipe'):
            pr.pipe=Pipe(BIN)
            with lock:live.append(pr.pipe)
        return projected(i,pool,pr.pipe)
    assert int(width)in range(1,10)
    try:
        with ThreadPoolExecutor(int(width))as executor:
            for i,group in enumerate(executor.map(worker,refs())):
                if i%500==0:
                    print(i,len(known),len(data),round(elapsed()-tic,2),flush=True)
                    guard(500_000_000)
                for k,items in group:
                    assert k not in known and k in pool
                    known.add(k)
                    if items is None:
                        unresolved.append(k);continue
                    count[len(items)]+=1
                    for j,t in enumerate(sorted(items,key=lambda x:sig(['d2-rank',pool[k],x['id']]))):
                        t['rank']=j+int(k in seen)
                        key=t['id']
                        assert key not in data and t['donor']==pool[k]
                        layers[t['rank']][t['cell']].append((sig(['d2-order',pool[k],key]),key))
                        data[key]=zlib.compress(raw(t),3)
    finally:
        for p in live:p.close()
    assert known==pool.keys()
    cells=Counter()
    for level,x in sorted(layers.items()):
        for cell,items in x.items():cells[cell]+=len(items)
        for pair in zip_longest(*[sorted(x[cell])for cell in ('1Elite','1Boss')]):
            rows.extend(v[1] for v in pair if v)
    assert len(data)==len(rows)
    folder=W/'source1';files=[]
    for j in range(0,len(rows),256):
        file=folder/f'{j//256}.bin';buf=bytearray();indices=[]
        for key in rows[j:j+256]:
            x=data.pop(key);indices.append([len(buf),len(x),sha(x)]);buf.extend(x)
        if not file.exists():put(file,buf)
        assert digest(file)==sha(buf)
        files.append(dict(path=file.name,sha=sha(buf),rows=indices))
    info=dict(base=folder.name,ready=stamp(),items=len(rows),seconds=elapsed()-tic,donors=len(known),
        by_donor=count,extra=sum(len(q)for q in layers[0].values()),unresolved=unresolved,cells=cells,
        contract=digest(W/'extend.json'),roster=sig(rows))
    print({**info,'unresolved':len(unresolved)},physical(folder))
    freeze(W/'act1.json',dict(info,files=files))


def test(mode='normal',domain='act1'):
    import policy2
    from verify2 import preflight,PR
    assert mode in ('normal','back')
    hist=domain=='history'
    base={'act1':'first-','history':'historic-','ordinary':'ordinary-'}[domain]
    values=Inputs(domain+'.json');x=[values[i]for i in range(16 if hist else 12)]
    if domain=='ordinary':assert {t['cell']for t in x}=={'2Weak','2Normal'}
    else:assert {t['cell']for t in x}==({'1Elite','1Boss','2Elite','2Boss'}if hist else {'1Elite','1Boss'})
    if hist:assert len({(t['src'],t['cell'])for t in x})==8
    dest=W/'reference'/(base+mode+'.gz')
    contract=read(W/'plan.json')
    if mode=='back':expected=read(W/'reference'/(base+'normal.gz'))['items'];x.reverse()
    with closing(Pipe(PR))as physical:
        for item in x:
            preflight(physical,item)
            f=physical(seed=item['seed'],prefix=item['prefix'],tape=[],depth=0,trace=True)['nodes'][0]
            if 'menu'in item:assert sig(f['m'])==item['menu'],str(f['m'])[:140]
    info=policy2.setup();items={}
    for item in x:
        b=board(item)
        z=policy2.decide(b)
        assert z['cfg']==contract['contract']['cfg']
        a=policy2.equiv(z);key=str(item['id'])
        if mode=='normal':
            alt=policy2.equiv(policy2.decide(b,dict(resalt_at=0,resalt_key=1700000000000000+item['id'])))
            assert a['root']==alt['root'] and a['picks'][:1]==alt['picks'][:1]
        else:
            assert a==expected[key]['base'];alt=None
        items[key]=dict(base=a,alt=alt,dt=z['dt'])
        print(key,item['cell'],a['pending'],a['hp'],round(z['dt'],3),flush=True)
    assert policy2.equiv(policy2.decide(board(x[0])))==items[str(x[0]['id'])]['base']
    final=policy2.identity(policy2.live)
    weights={str(Path(n).resolve().relative_to(ROOT)):digest(Path(n)) for n in final['loaded']if n.endswith(('.pt','.bin','.safetensors','.npy'))}
    assert weights==contract['contract']['model']
    publish(dest,dict(boot=info,items=items,final=final))
def entry(*sample,domain='act1'):
    from library2 import Dataset
    plan=read(W/'plan.json')['plan']
    hist=domain=='history'
    base={'act1':'first-','history':'historic-','ordinary':'ordinary-'}[domain]
    a,b=[read(W/'reference'/(base+k+'.gz'))['items']for k in ('normal','back')]
    assert len(a)==(16 if hist else 12) and all(t['base']==b[k]['base']for k,t in a.items())
    changed=sum(t['base']['tape']!=t['alt']['tape']for t in a.values());assert changed
    assert len(sample)>=2
    signed={}
    for label in sample:
        db=Dataset(only=[W/'validation'/label],verify=True)
        keys=set()
        for key in db.keys():
            v=db.battle(key);i=str(v['parent']['id'])
            if hist:assert v['source']in ('legacy-A1','legacy-A2','paired-A1','paired-A2')
            elif domain=='ordinary':assert v['source']=='fresh-ordinary'
            else:assert v['source']=='fresh-A1'
            if i in a:
                assert sig(a[i]['base'])==v['witnesses']['issued']
                keys.add(i)
            assert signed.setdefault(i,v['proof'])==v['proof']
        assert keys==set(a)
    publish(W/(domain+'-permit.json'),dict(plan=plan,source=digest(W/(domain+'.json')),changed=changed,
        samples=sample,checks=signed,base=digest(W/'reference'/(base+'normal.gz')),back=digest(W/'reference'/(base+'back.gz'))))
    print(domain+' gate',len(signed),changed,sum(t['base']['pending']for t in a.values()))
