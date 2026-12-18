"""Re-audit P0 prefixes and precommitted selection independently of any arena answer."""
from review1 import journey,arena
from service1 import *
def verify():
    import rp_collect,rp_eligibility
    gc.disable();safe(True);p=Z/'main'
    cfg=locked();src=obj(p/'donor.json.gz');rows=src['parents']
    assert [r[0] for r in rows]==registry()['roles']['confirm'][:cfg['supply']]
    assert load(src['order'])==[['main','donor',s,['P0']] for s,*_ in rows]
    models={W:WEIGHT['ckpt'],**{n:r['ref'] for n,r in read(p/'frozen.json')['models'].items()}}
    assert len(models)==10
    tr=rp_collect.Trace()
    cases=defaultdict(list);usage=Counter();issues=[]
    for j,(s,ref,listed,ok) in enumerate(rows):
        if j%64==0:safe(True);print(j,flush=True)
        x=load(ref);assert s==x['seed'] and x['task']==['main','donor',s,['P0']]
        if not ok:
            assert x['status']=='error' and not listed
            issues.append([s,ref]);continue
        rec=x['record'];a=rec['data'];w=a['world'];v=journey(a,'P0',s)
        for k in ('b_passed','c_passed','b_quotes','c_quotes','battles'):usage[k]+=v.get(k,0)
        if x['ok']:
            rp_collect.same(w,tr.run(s,w['tape']))
            assert v['status'] in ('Death','Boss2Clear')
        else:
            z,stop=rp_eligibility.recover(x,tr);assert stop==x['truncated'] and z==listed
            usage['truncated']+=1
        assert listed==[[i,r['room'],r['start'],r['encounter']] for i,r in enumerate(rec['entries'])]
        for i,r in enumerate(rec['entries']):
            assert r['job']['prefix']==w['tape'][:r['start']] and r['job']['seed']==s
            assert any(t['entry']==r['public'] and t['step']==r['start'] for t in w['ov_fights'])
        for g in TIERS:
            variants=[r for r in listed if r[1]==g]
            if not variants:continue
            i,_,step,enc=sorted(variants,key=lambda r:key('confirm',g,s,r[2]))[0]
            cases[g].append(dict(seed=s,parent=ref,j=i,start=step,room=g,enc=enc,order=sorted(models,key=lambda n:key('order',g,s,n))))
    tr.close()
    take=min(cfg['rooms'],*[len(cases[g]) for g in TIERS])
    selected=[r for g in TIERS for r in sorted(cases[g],key=lambda r:key('confirm',g,r['seed']))[:take]]
    selected.sort(key=lambda r:key('dispatch',r['room'],r['seed']))
    assert read(p/'test.json')['models']==models
    assert selected==load(read(p/'test.json')['slate'])
    report=dict(parent=pin(p/'donor.json.gz'),starts=len(rows),eligible={k:len(v) for k,v in cases.items()},
          origins=len({x['seed'] for x in selected}),selected=take,issues=issues,confirmed=sig(selected),usage=usage)
    print(report);emit('supply.json',report)
if __name__=='__main__':verify()
