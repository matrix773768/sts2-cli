"""Original serial P. No inference across slots. Retain FULL evidence in the private archive."""
from flow import *
from roster1 import census
def locked():
    ac,g,h,plan,pin=afterpilot()
    freeze=get('freeze.json');codes(freeze['code'])
    assert freeze['manifest']==digest(native.LOCK)and freeze['registry']==pin
    for f in ('disposition','reserved'):assert digest(OUT.parent/(f+'.json'))==freeze[f]
    m=get('manifest.json')
    assert m==native.gather(plan,pin,g,h)
    native.audit_index(m,plan,pin,g,h)
    counts=census(m,get('registry.json'))
    print('checked',counts,flush=True)
    return ac,g,h,m,freeze['manifest']
class WithEvidence:
    def __init__(self,c,cfg,host,h):
        assert cfg==P_CONFIG
        self.c=c
        self.lab=c.lab
        self.p=h.Reference(self,cfg,host)
    def battle(self,b,cfg):
        assert cfg==P_CONFIG
        self.last=self.c.battle(b,cfg)
        return self.last
    def execute(self,r):
        self.last=None
        v=self.p.battle(r)
        t=self.last;w=t['world']
        assert t['verification']=='FULL'and t['verified']and w['por']['cap']==192
        assert v['proof']==sha(self.lab.encode(t['proof']))
        assert t['proof']['actual']and t['proof']['outside']
        v['native']=dict(proof=t['proof'],first=w['audit_root_public'],cap=w['por']['cap'],counts=w['por']['counts'],
            budget=[z['stats']['steps']for z in w['search_log']],status=w['status'],offset=t['offset'],
            actions=w['settled'][0]['actions'],policy_ns=t['policy_ns'],verified=t['verification'])
        return v
def benchmark():
    ac,g,h,m,stamp=locked()
    writeout('batches/'+str(time.time_ns())+'.json',dict(manifest=stamp,at=now(),arm='P',code=codepins(),processes=1))
    t0=time.perf_counter()
    with ac.human()as info,closing(g.Probe('g3'))as warm:
        orig=WithEvidence(*info,h)
        for i,row in enumerate(m['rows']):
            guard()
            path=native.baseline_file(row['slot'])
            if path.exists():
                prior=read(path)
                assert (prior['slot'],prior['public'],prior['lock'])==(row['slot'],row['public'],stamp)
                continue
            # Kept separate from the immutable manifest. This counter never feeds the policy.
            v=None
            try:
                r=native.restore(row,m)
                v=orig.execute(r)
                t=time.perf_counter_ns()
                v.update(h.inspect(r,v,warm))
                v['observe_ns']=time.perf_counter_ns()-t
                assert v['ok']and v['arm']=='P'and v['whole']>0
                write(path,dict(slot=row['slot'],public=row['public'],lock=stamp,result=v))
            except Exception:
                record_failure('P',i)
                if v is not None:writeout(f'faults/{time.time_ns()}.gz',dict(index=i,manifest=stamp,record=v))
                raise
            if i in (0,7)or (i+1)%32==0:
                print('FULL + G3',i+1,'elapsed',round(time.perf_counter()-t0,2),flush=True)
    files={p.stem:digest(p)for p in sorted((OUT/'reference').glob('*.gz'))}
    assert set(files)=={r['slot']for r in m['rows']}
    writeout('reference.json',dict(files=files,manifest=stamp,at=now(),pins=codepins()))
if __name__=='__main__':benchmark()
