"""Single-version assignment. Admission and old results cannot change the sample."""
from arena9 import *
import types
from world9 import attach,live
from take9 import p2,complete,take
REG='3a0d3d25675bdfa42b8389b922afa664ade080c10f0a752e10de3eea053c474e'
FIXED='86dea0ef80df73c09e0ec826891ac05ced0b8ed4fdb68ef2d5a179aab3161541'
def bundle():
    # TREE-9 owns space checks. Keep every binding and signature predicate
    # of restore1.load_locked, substitute the job-specific capacity callback
    # only in this private function namespace. Never change a historical file.
    def check():
        guard();assert not (PANEL/'hold').exists()
    oldload=restore1.load_locked
    return types.FunctionType(oldload.__code__,dict(oldload.__globals__,disk_check=check))(MANIFEST)
def reg():
    assert digest(OUT/'registry.json')==REG and digest(OUT/'batches/fixed-576.json')==FIXED
    assert get('registry.json')==plan()
def pinfiles():
    return {f:digest(HERE/f)for f in ('build9.py','local9.py','arena9.py','take9.py','world9.py','lab9.py','panel9.py')}
def freeze(tag):
    verify();reg()
    assert (OUT/f'dev/{tag}-tests.json').is_file()
    built=get(f'build/{tag}/inputs.json')
    sources={f.name:digest(f)for f in HERE.glob('*.rs')}
    assert all(built['overlay'][k]==v for k,v in sources.items())
    x=dict(tag=tag,source=sources,host=pinfiles(),old=digest(old.OUT/'closed.json'),assets=math8.inputs(),compiler=get(f'build/{tag}/pin.json'),
     engine=digest(binary(tag)),h2=digest(H2/'meta.json'),legacy=digest(former('dune1')),relay=digest(former('relay2')),model=digest(network()),
     timing='one worker interleaved per entry, no policy cache between decisions; excluded FULL + ledger',quota={k:384 if k in CELLS[2:4] else 256 for k in CELLS},
     study='first 12 per cell D/S common settings, v30 on A1 ordinary supported, U all, P192 all',
     panel=MANIFEST,registry=REG,fixed=FIXED,config=digest(ROOT/'configs/rep-outer-official.json'),arms=config(),
     natural=32,objective='actual cumulative paid + 155 death + 3 per drink + 12 per discarded. a51 finite actual payment and death head.',
     feature='NNUE5 native endpoint 0x050302. Unknown class by public name. No enemy price correction.',
     controller='E58',foreign=0,at=now(),base=HEAD)
    h=save(f'{tag}/freeze.json',x)
    write(OUT.parent/f'{tag}-freeze.json',dict(digest=h,at=now(),reg=REG,panel=MANIFEST))
    info('frozen',tag,h)
def locked(tag):
    guard(True);verify()
    f=get(f'{tag}/freeze.json')
    assert digest(OUT/f'{tag}/freeze.json')==read(OUT.parent/f'{tag}-freeze.json')['digest']
    assert tag==f['tag'] and f['registry']==REG and f['fixed']==FIXED
    assert f['host']==pinfiles() and f['config']==digest(ROOT/'configs/rep-outer-official.json')
    assert f['source']=={k:digest(HERE/k)for k in f['source']}
    assert digest(OUT/'registry.json')==REG and f['engine']==digest(binary(tag))
    assert digest(former('dune1'))==f['legacy'] and digest(former('relay2'))==f['relay']
    assert math8.inputs()==f['assets'] and f['arms']==config()
    return f
def physical(b):
    return sha(raw([b['seed'],b['prefix']]))
def pool(group,n):
    sig=get(f'batches/{group}-{n}.json');db=registry(group)
    assert len(sig)==n
    order=defaultdict(list)
    for i,h in enumerate(sig):
        path=OUT/f'p2/{group}/{i:04}.gz';assert digest(path)==h
        z=read(path);w=z['world']
        assert (z['i'],z['master'],w['world'])==(i,db[i]['master'],db[i]['seed'])
        count=Counter()
        for j,e in enumerate(w['ov_fights']):
            key=str(e['entry']['act'])+e['room']
            if key not in CELLS or key in CELLS[2:4]:continue
            order[key].append((count[key],i,j,group));count[key]+=1
    return {k:sorted(v)for k,v in order.items()}
def assignments(tag):
    f=locked(tag);bun=bundle();m,reg,_=bun
    order=pool('fixed',576)
    if any(len(v)<256 for v in order.values()):
        for n in range(64,257,64):
            if not (OUT/f'batches/extension-{n}.json').exists():take('extension',n,3)
            extra=pool('extension',n)
            if all(len(v)+len(extra.get(k,[]))>=256 for k,v in order.items()):
                for k in order:order[k]+=extra.get(k,[])
                break
    items=[];available={}
    for cell in CELLS:
        if cell in CELLS[2:4]:
            group=sorted((r for r in m['rows'] if '1'+r['room']==cell),key=lambda r:(r['rank'],r['slot']))
            assert len(group)==384 and set(Counter(r['enc'] for r in group).values())=={64}
            available[cell]=len(group)
            for i,r in enumerate(group,1):
                entry=restore1.trusted_entry(bun,r['slot'])
                assert r['public']==entry['public'] and r['donor']==entry['donor']
                items.append(dict(cell=cell,rank=i,slot=r['slot'],entry_sha256=physical(entry['prefix']),source='eb',donor=r['donor'],public=r['public']))
        else:
            available[cell]=len(order[cell]);assert available[cell]>=256
            for rank,(_,i,j,g) in enumerate(order[cell][:256],1):
                z=get(f'p2/{g}/{i:04}.gz');w=z['world'];e=w['ov_fights'][j]
                h=physical(dict(seed=w['world'],prefix=w['tape'][:e['step']]))
                items.append(dict(cell=cell,rank=rank,slot=f'{cell}-{rank:03}',entry_sha256=h,source=g,i=i,j=j,donor=sha(z['master'].encode())[:16]))
    items.sort(key=lambda x:(x['rank'],CELLS.index(x['cell'])))
    assert len(items)==len(set(r['slot']for r in items))==len(set(r['entry_sha256']for r in items))==2304
    for n,r in enumerate(items):
        a='EPU'+('G' if r['cell'] in CELLS[:2] else '')+('DS' if r['rank']<=12 else '')
        j=(r['rank']-1+CELLS.index(r['cell']))%len(a);a=a[j:]+a[:j]
        r['order']=a[::-1] if (r['rank']-1)//len(a)%2 else a
        r['n']=n
    assert Counter(r['cell'] for r in items)==f['quota']
    return dict(items=items,available=available,freeze=digest(OUT/f'{tag}/freeze.json'))
def plan_bytes(a):return csvbytes([{k:r[k]for k in ('slot','cell','entry_sha256')}for r in a['items']])
def allocate(tag):
    a=assignments(tag)
    ka=save(f'{tag}/allocation.json',a);kp=save(f'{tag}/plan.csv',plan_bytes(a))
    write(OUT.parent/f'{tag}-assignment.json',dict(at=now(),allocation=ka,manifest=kp,freeze=a['freeze']))
    info('assigned',ka,kp,a['available'])
def planned(tag):
    a=get(f'{tag}/allocation.json');p=read(OUT.parent/f'{tag}-assignment.json')
    assert p['allocation']==digest(OUT/f'{tag}/allocation.json') and p['manifest']==sha(plan_bytes(a))
    assert a['freeze']==p['freeze']==digest(OUT/f'{tag}/freeze.json')
    return a
def load(item,v,bun):
    if item['source']=='eb':
        r=restore1.trusted_entry(bun,item['slot']);assert r['public']==item['public']
    else:
        z=get("p2/{source}/{i:04}.gz".format(**item))
        r=intake(v,dict(z,j=item['j']))
    assert item['donor']==r['donor'] and item['entry_sha256']==physical(r['prefix'])
    assert str(r['prefix']['act'])+r['prefix']['room']==item['cell']
    return r
def logbook(tag,name,obj):
    return save(f'{tag}/{name}',obj)
def ledger(h,r,x):
    v=h.ask(**hdr(r['prefix']),ledger=x['tape'])
    assert v['fees']==x['fees'] and v['hp']==x['settled']
    if 'rows'in x:assert v['keys']==[a['k']for a in x['rows']]
    return v
def fixed(tag,stop=2304):
    f=locked(tag);plan=planned(tag);bun=bundle()
    started=time.time();nr=Counter()
    with closing(Arena(tag,f['arms']))as h:
        h.warm()
        for it in plan['items'][:stop]:
            r=None
            for a in it['order']:
                guard();k=f"fixed/{a}/{it['slot']}.gz"
                if (OUT/tag/k).exists():continue
                if r is None:r=load(it,h.v,bun)
                issue=logbook(tag,f"issued/{a}/{it['slot']}/{time.time_ns()}.json",dict(freeze=plan['freeze'],item=it,at=now()))
                row=dict(slot=it['slot'],arm=a,freeze=plan['freeze'],identity=it['entry_sha256'],donor=r['donor'],issue=issue,
                  start=r['prefix']['entry'],enc=r['prefix']['enc'],public=r['public'],when=now())
                try:
                    x=h.run(r,a)
                    if 'gap' not in x:
                        t=time.perf_counter_ns()
                        x['ledger']=ledger(h.h,r,x)
                        x['proof_time']+=time.perf_counter_ns()-t
                        if a=='U':
                            for q in x['rows']:q.pop('s',None)
                    row.update(status=x.get('gap','FULL'),result=x)
                except Exception:
                    row.update(status='error',exception=traceback.format_exc())
                    logbook(tag,'failures/'+str(issue)+'.gz',orjson.dumps(row));info('failed',it['n'],a,row['exception'][-480:])
                    # Record the failing attempt as X, never substitute a different
                    # policy. Process failures require a fresh single-worker job.
                    logbook(tag,k,orjson.dumps(row))
                    raise
                nr[a,row['status']]+=1;logbook(tag,k,orjson.dumps(row))
                if row['status']!='FULL' and a!='G':info('gap',it['n'],a,row['status'])
            if (it['n']+1)%32==0 and r is not None:
                info('fixed',it['n']+1,round(time.time()-started),nr)
    logbook(tag,f'batches/{time.time_ns()}.json',dict(end=now(),start=started,count=[[a,k,n]for (a,k),n in nr.items()]))
def natural(tag):
    f=locked(tag);z=registry('natural')
    for a in ('P2','E'):
        ss=p2() if a=='P2' else attach()
        try:
            with closing(Tree(tag))as h:
                for i,world in enumerate(z[:f['natural']]):
                    guard();k=f'natural/{a}/{i:03}.gz'
                    if (OUT/tag/k).exists():continue
                    logbook(tag,f'issued/natural/{a}/{i}/{time.time_ns()}.json',dict(at=now(),i=i))
                    if a=='P2':x=complete(ss,i,world)
                    else:x=live(ss,h,world,f['arms']['E'])
                    logbook(tag,k,orjson.dumps(dict(i=i,arm=a,freeze=digest(OUT/f'{tag}/freeze.json'),result=x)))
                    info(a,i,x['status'],len(x['world']['settled']))
        finally:ss.lab.close()
if __name__=='__main__':
    if sys.argv[1]=='fixed':fixed(sys.argv[2],*map(int,sys.argv[3:]))
    else:{'lock':freeze,'allocate':allocate,'natural':natural}[sys.argv[1]](sys.argv[2])
