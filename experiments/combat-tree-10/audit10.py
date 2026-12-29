"""Independent physical replay, input binding, pricing and decision check.
The reviewer never invokes either playing policy."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from resume10 import source,LOCK,PLAN
from panels10 import *
import coldread8 as cold
from recount10 import tree,anchor
from functools import lru_cache
@lru_cache(None)
def inventory():
    assert digest(HIST/'inventory.gz')==read(HIST/'closed.json')['inventory']['sha256']
    return nine.get('inventory.gz')
def history(k):
    h=inventory()['run01/'+k]['sha256']
    assert digest(HIST/k)==h
    return nine.get(k),h
def panelrow(it,group,a):
    s=it['slot']
    if group=='legacy'and a in ('P','G'):
        y,h=history(f'a4/fixed/{a}/{s}.gz')
        audit=history(f'review/a4/full/{s}.gz')[0]
        assert audit['arms'][a]['receipt']==h and audit['arms'][a]['status']==y['status']
        assert y['freeze']==digest(HIST/'a4/freeze.json')
    else:
        k=f'result/{group}/{a}/{s}.gz'
        h=digest(OUT/k);y=get(k)
        assert y['freeze']==LOCK and y['panel']==group and y['cell']==it['cell']
        folder=OUT/'issued'/group/a/s
        stamps=[f for f in folder.glob('*.json') if digest(f)==y['issue']]
        rec,=stamps
        assert all(read(rec)[k]==y[k]for k in ('freeze','donor','identity','arm','slot','panel','cell'))
    assert y['identity']==it['entry_sha256']and y['donor']==it['donor'] and y['slot']==s and y['arm']==a
    return y,h
def verifyone(it,group,bun,probe,cfg):
    r=source(it,probe,bun)
    b=r['prefix'];req=hdr(b);start=b['entry']
    assert sha(raw([req['seed'],req['prefix']]))==it['entry_sha256']
    outcomes={};counts=Counter()
    results={}
    for a in ('PTG' if group=='legacy'and it['cell'] in CELLS[:2] else 'PT'):
        z,h=panelrow(it,group,a)
        assert z['public']==r['public'] and z['start']==start and b['enc']==z['enc']
        u=outcomes[a]=dict(receipt=h,status=z['status'])
        if z['status']!='FULL':
            assert a!='P'
            u['reason']=z.get('error',z.get('result',{}).get('bars',z['status']))
            continue
        x=z['result'];results[a]=x
        assert cold.settlement(x)==len(req['prefix'])
        assert x['arm']==a and x['projection'][0]==r['public'] and x['proof']['trace']['world']==req['seed']
        f=cold.physical_replay(probe,req,x)
        assert f==r['frame']
        assert x['whole']>0 and x['proof_time']>0
        u.update({k:x[k]for k in ('won','settled','paid','drink','discard','whole')})
        u.update(actions=len(x['tape']),tape_sha=sha(raw(x['tape'])))
        if a=='T':
            u['backend']=x['backend']
            if x['backend']=='native':
                assert x['bars']
                counts+=tree(x,cfg)
            else:
                assert it['cell']in CELLS[:2] and x['backend']=='v30'
                m=x['math']
                assert not m['off'] and m['death']!=x['won'] and m['tape']==x['tape'] and m['paid']==x['fees']
                assert all(0<i<=n for i,n in m['law']) and len(m['law'])==len(x['tape'])
                counts['mathroots']+=len(m['quotes'])
                counts['mathmenus']+=sum(q['m'] for q in m['quotes'])
                for q in m['quotes']:
                    assert not q['sampled'] and q['quote']==q['report']['F'][q['j']][-1]
    if 'G'in results:
        counts['matched_menus']=anchor(results['T'],results['G'])
    return dict(slot=it['slot'],group=group,donor=it['donor'],cell=it['cell'],enc=b['enc'],entry=start,
       identity=it['entry_sha256'],public=r['public'],arms=outcomes,counts=counts,freeze=LOCK)
def lane(group,i,m,mode):
    cfg=locked()['cfg']
    items=entries(group)[i::m]
    bun=p.bundle() if any(it['source']=='eb' for _,it in items)else None
    n=0
    with closing(pv.g.Probe('g3'))as probe:
        for name,it in items:
            k=f"audit/{name}/{it['slot']}.gz"
            if mode=='follow':
                while not (OUT/f"result/{name}/T/{it['slot']}.gz").is_file() or (name=='fresh'and not (OUT/f"result/fresh/P/{it['slot']}.gz").is_file()):
                    guard(); time.sleep(4)
            if mode not in ('follow','full') and (OUT/k).is_file():continue
            if mode=='ready' and not (OUT/f"result/{name}/T/{it['slot']}.gz").exists():continue
            if mode=='ready' and name=='fresh'and not (OUT/f"result/fresh/P/{it['slot']}.gz").exists():continue
            guard()
            try:one=verifyone(it,name,bun,probe,cfg)
            except Exception:
                info('failed',name,it['slot']);raise
            if (OUT/k).is_file():assert get(k)==one
            else:save(k,orjson.dumps(one))
            n+=1
            if n%200==0:info('verified',group,i,n)
    return n
def pre():
    assert digest(OUT/'freeze.json')==LOCK and digest(OUT/'assignment.json')==PLAN
    assert digest(OUT/'intake-repair.json')=='dec93a02255520d3cb4833f68cf9aedc7bd6b33d3f76426a3e63c81545b14e1c'
    repair=get('intake-repair.json')
    assert digest(HOME/'resume10.py')==repair['adapter']
    assert all(digest(OUT/k)==h for k,h in repair['before'].items())
    assert assignment()==dict(legacy=old_items(),fresh=new_items())
def main(group,m,mode):
    pre()
    with ProcessPoolExecutor(max_workers=m,mp_context=get_context('spawn'))as pool:
        jobs=[pool.submit(lane,group,i,m,mode)for i in range(m)]
        n=sum(x.result()for x in jobs)
        info('audited',group,n)
        if group=='both' and mode in ('follow','full'):
            assert n==4352
            save(f'reviewed/{time.time_ns()}.json',dict(n=n,at=now(),reviewer=digest(__file__),math=digest(HOME/'recount10.py'),freeze=LOCK))
if __name__=='__main__':main(sys.argv[1],int(sys.argv[2]),sys.argv[3])
