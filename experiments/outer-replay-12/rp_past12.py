"""Legacy census outside the frozen training pool. Non-H sources never enter the optimizer."""
from domain12 import *
from rp_index12 import IDX,idxset,fast,put5
from rp_history12 import KEYS
from collections import Counter
import gc,traceback
PAST=JOB/'review/past.json.gz'
def inventory():
    selected={(q['tag'],q['seed']):q['counts'] for r in fast(idxset('old'))['refs'] if (q:=fast(open_pin(r)))}
    rows=[];probes=[];noted=set()
    def survey(k,role,s,a,rr,digest,ref0=None):
        group=(k,role,a)
        z=selected.get(('rp'+str(k),s)) if role in ('main','paired','supplement') and a=='H' else None
        if z:assert len(rr)==z['raw']
        res=dict(rp=k,role=role,seed=s,arm=a,source=digest,raw=len(rr),indexed=sum(bool(
              x.get('file') or x.get('digest') or x.get('ref')) for x in rr),
              valid_terminal=sum(x.get('inside',True) and x.get('status') in ('Death','Victory') for x in rr),
              eligible_source=bool(z),verified=z['recovered'] if z else 0,unknown=0 if z else len(rr))
        if not z and rr and group not in noted:
            noted.add(group)
            try:
                if k==0:
                    v=fast(open_pin(ref0))
                    ref=fast(open_pin(v['receipts'][0]))['file']
                    assert ref['sha256']==rr[0]['digest']
                elif k==6:ref=rr[0]['ref']
                else:ref=rr[0]['file']
                x=fast(open_pin(ref))
                x=x.get('record',x)
                assert x['seed']==s
                ok=bool(x.get('verified') and x.get('world',{}).get('rows'))
                res.update(probed=1,verified=int(ok),unknown=len(rr)-1)
                probes.append(dict(group=group,seed=s,ref=ref,ok=ok,identity=x.get('identity')))
            except Exception:
                probes.append(dict(group=group,seed=s,ok=False,exception=traceback.format_exc()[-300:]))
        rows.append(res)
    gc.disable()
    for k,r in enumerate((PREV,ONE,TWO,THREE,FOUR)):
        meta=fast(r/'results/manifest.json')
        for f,h in meta.items():
            if not ((k==0 and f.endswith('/records.json.gz')) or (k in (1,2) and f.endswith('/groups.json.gz')) or
                    (k in (3,4) and '/owners/' in f and f.endswith('.json.gz'))):continue
            x=old(f,r)
            role=f.split('/')[0]
            if k<=2:
                for v in (x['groups'] if k==0 else x):survey(k,role,v['seed'],v['arm'],v['rows'],h,v.get('summary'))
            else:survey(k,role,x['meta']['seed'],x['meta']['method'],x['rows'],h)
            del x
            gc.collect()
        print(k,len(rows),flush=True)
    for f in sorted((FIFTH/'study').glob('*/done.json')):
        role=f.parent.name
        z=read(f)
        open_pin(z['plan'])
        for ref in z['files']:
            v=fast(open_pin(ref))
            rr=[fast(open_pin(x)) for x in v['receipts']]
            survey(5,role,v['seed'],v['method'],rr,ref['sha256'])
    for r in old('problems.json.gz',SIX):
        survey(6,r['role'],r['seed'],'fixed-menu',[r],r['ref']['sha256'])
    prior=read(JOB/'design/partition.json')
    ids={q['seed'] for q in prior['canon']}
    assert not {x['seed'] for x in rows}&ids
    assert sum(q['eligible_source'] for q in rows)==len(selected)==41
    return dict(archive=rows,probes=probes,prior=pin(KEYS),labels=fast(KEYS)['registered'],
       old_groups=pin(idxset('old')),worlds=len({x['seed'] for x in rows}),
       note='RP6 indexes real ancestor pointers and not synthetic endpoints. Counted audit rows are not disjoint trajectories.')
if __name__=='__main__':
    gate(0,False)
    if not PAST.exists():
        start=time.time()
        obj=inventory()
        print('probed',len(obj['probes']),'usable',sum(x['ok'] for x in obj['probes']),flush=True)
        print(put5(PAST,dict(obj,duration=time.time()-start)),flush=True)
