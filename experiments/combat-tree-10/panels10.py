"""Single-version evaluation on legacy physical entries and first-exposure new entries."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from host10 import *
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
p.guard=guard
REG='22826ea3a80dfa32cd391e933ce73074c8769d2e09ecabd30ec82f97707aeaad'
def old_items():
    assert digest(HIST/'a4/plan.csv')=='1158c4a2f0b6199cd4b2f36ca4b815ee7ab271a0698088b2cf60e61aebfd3d6d'
    items=nine.get('a4/allocation.json')['items']
    assert len(items)==2304
    return items
def new_items():
    assert digest(OUT/'registry.json')==REG
    assert digest(OUT/f'batches/fresh-{N}.json')=='152a6f24b0def5552429978365fa6706332d638d5aac722d8bd9aac46d4a7ab4'
    w=get('registry.json')['worlds']['fresh']
    receipts=get(f'batches/fresh-{N}.json')
    order=defaultdict(list)
    for i,(who,h) in enumerate(zip(w,receipts,strict=True)):
        key=f'p2/fresh/{i:04}.gz'
        assert digest(OUT/key)==h
        z=get(key);u=z['world']
        assert z['i']==i and z['master']==who['master'] and u['world']==who['seed']
        count=Counter()
        for j,e in enumerate(u['ov_fights'][:len(u['settled'])]):
            c=str(e['entry']['act'])+e['room']
            if c not in CELLS:continue
            order[c].append((count[c],i,j,p.physical(dict(seed=u['world'],prefix=u['tape'][:e['step']])),sha(who['master'].encode())[:16]))
            count[c]+=1
    data=[]
    for c in CELLS:
        for n,(_,i,j,identity,donor) in enumerate(sorted(order[c])[:256],1):
            data.append(dict(slot=f'{c}-{n:03}',rank=n,cell=c,source='fresh',i=i,j=j,entry_sha256=identity,donor=donor))
    return sorted(data,key=lambda v:(v['rank'],CELLS.index(v['cell'])))
def binds(tag):
    files=['local10.py','job10.py','take10.py','build10.py','look10.rs','confirm10.inc','host10.py','panels10.py','dose10.py']
    pr=OUT/'build'/tag
    from build10 import overlay,looksource
    assert looksource(tag)==(pr/'look10.rs').read_bytes()
    assert overlay((H2/'source/src/bin/collect.rs').read_bytes().decode()).encode()==(pr/'collect.rs').read_bytes()
    return dict(files={k:digest(HOME/k)for k in files},exe=binary(tag),build=digest(pr/'pin.json'),
      registry=REG,old=PARENT,h2=digest(H2/'meta.json'),assets=math8.inputs(),panel=MANIFEST,
      official=digest(ROOT/'configs/rep-outer-official.json'),head=HEAD)
def freeze(tag,cfg):
    verify();guard(True)
    assert cfg['scope']=='original'
    assert get('compat.json')['sizes']
    assert digest(OUT/'registry.json')==REG and registration()==get('registry.json')
    h=save('freeze.json',dict(at=now(),tag=tag,cfg=cfg,binds=binds(tag),
      endpoints='Donor-cluster paired wins and settled HP. All assigned, death zero, unresolved zero and excluded from completion. Absolute difference to G <=0.1 on all 316. Strict >99% coverage.'))
    write(OUT.parent/'freeze.json',dict(sha=h,previous=PARENT))
    info('locked',h)
def locked():
    verify();guard(True)
    assert digest(OUT/'freeze.json')==read(OUT.parent/'freeze.json')['sha']
    f=get('freeze.json')
    assert f['binds']==binds(f['tag'])
    return f
def allocate():
    locked()
    d=dict(legacy=old_items(),fresh=new_items())
    assert len({q['entry_sha256'] for r in d.values()for q in r})==sum(map(len,d.values()))
    assert not set(x['donor']for x in d['legacy'])&set(x['donor']for x in d['fresh'])
    h=save('assignment.json',d)
    write(OUT.parent/'assignment.json',dict(sha=h,freeze=digest(OUT/'freeze.json'),at=now()))
    info('assignment',h,{k:Counter(x['cell']for x in v)for k,v in d.items()})
def assignment():
    a=read(OUT.parent/'assignment.json')
    assert a['sha']==digest(OUT/'assignment.json') and a['freeze']==digest(OUT/'freeze.json')
    return get('assignment.json')
def load(it,probe,bun):
    if it['source']!='fresh':return p.load(it,probe,bun)
    z=get("p2/fresh/{i:04}.gz".format(**it))
    r=p.intake(probe,dict(z,j=it['j']),'fixed')
    assert r['donor']==it['donor'] and p.physical(r['prefix'])==it['entry_sha256']
    assert str(r['prefix']['act'])+r['prefix']['room']==it['cell']
    return r
def entries(group):
    plan=assignment()
    if group=='both':return [(k,v) for k in ('legacy','fresh')for v in plan[k]]
    return [(group,v)for v in plan[group]]
def shard(group,arm,i,m):
    f=locked()
    sig=digest(OUT/'freeze.json')
    jobs=entries(group)[i::m]
    bun=p.bundle() if any(r['source']=='eb' for _,r in jobs)else None
    with closing(Host(f['tag'] if arm=='T' else 'original',arm=='T'))as v:
        for j,(panel,it)in enumerate(jobs):
            guard()
            key=f"result/{panel}/{arm}/{it['slot']}.gz"
            if (OUT/key).exists():
                assert get(key)['freeze']==sig
                continue
            row=dict(slot=it['slot'],cell=it['cell'],donor=it['donor'],arm=arm,identity=it['entry_sha256'],freeze=sig,panel=panel)
            issue=save(f"issued/{panel}/{arm}/{it['slot']}/{time.time_ns()}.json",dict(row,at=now()))
            r=load(it,v.probe,bun)
            row.update(issue=issue,start=r['prefix']['entry'],enc=r['prefix']['enc'],public=r['public'])
            try:
                x=v.play(r,f['cfg']) if arm=='T' else v.original(r)
                assert x['projection'][0]==row['public'] and x['proof'] and x['arm']==arm
                row.update(result=x,status='FULL')
            except Unsupported as exc:
                row.update(status='GAP',error='v30-live',partial=exc.args[0])
            except Exception:
                row.update(status='GAP',error=traceback.format_exc())
                save(key,orjson.dumps(row))
                raise
            save(key,orjson.dumps(row))
            if j%80==0:info('issued',panel,arm,i,j,len(jobs),guard())
    return len(jobs)
def run(group,arm,m):
    assert (arm=='P'and group=='fresh')or (arm=='T'and group in ('legacy','fresh','both'))
    assert 1<=m<=6
    with ProcessPoolExecutor(max_workers=m,mp_context=get_context('spawn'))as pool:
        jobs=[pool.submit(shard,group,arm,i,m)for i in range(m)]
        info('evaluated',arm,group,sum(x.result()for x in jobs))
if __name__=='__main__':
    if sys.argv[1]=='freeze':
        from dose10 import config
        freeze(sys.argv[2],config(sys.argv[3]))
    elif sys.argv[1]=='allocate':allocate()
    else:run(*sys.argv[1:3],int(sys.argv[3]))
