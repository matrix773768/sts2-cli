
"""Cold independent replay of all finite upper policies, with cross-rung consistency checks."""
from rivalread8 import value,terminal,unpack
from inter8 import *
from band8 import TIERS
def read_all(tag,label,levels,which='all'):
    preflight()
    pool=read(Z/'stops/stops21.gz')['stops']
    keys={i for i,v in enumerate(pool)if v['q']==0 and v['constraint']=='open'}
    if which=='stress':keys={283,481,511,512}
    else:assert len(keys)==144
    begin=NS()
    done={i:[]for i in keys};proofs=Counter()
    with worker8(tag)as u:
        for tier in range(int(levels)):
            files={int(p.stem):p for p in (Z/f'duel/{label}/{tier}').glob('*.gz')}
            need={i for i in keys if not done[i] or not done[i][-1]['pass2']}
            assert set(files)==need, (tier,sorted(need-set(files)))
            for i,p in sorted(files.items()):
                x=read(p);v=pool[i];g,s=subject(v)
                assert x['tag']==tag and x['cfg']==TIERS[tier] and x['i']==i and x['stop']==v['id']
                assert x['unit']==10**9 and x['lo']<=x['hi'] and x['lo']<=x['ledger']['lo']
                audit=None
                if x['hi']!=INF:
                    start=NS()
                    audit=value(u,v,x)
                    audit.update(read_ns=NS()-start)
                    assert audit['n']==x['count']and x['lo']<=F(audit['ev'])*10**9<=x['hi']
                    proofs[tier]+=1
                else:assert not x['pi']and not x['count']
                step=dict(level=tier,low=x['lo'],upper=x['hi'],ns=x['elapsed'],verify=x['check_ns'],result=audit,
                     states=x['visited'],actions=x['checked'],outcomes=x['outcomes'],work=x['work'],rows=x['rows'],faults=x['cycles'],cuts=x['cuts'],cutoff=x['cutoff'])
                done[i].append(step)
                paid=sum(r['ns']for r in done[i]);upper=min(r['upper']for r in done[i]);lower=max(r['low']for r in done[i])
                candidate=lower<=upper<=lower+2000000000
                t=x['ledger']
                assert (t['cost'],t['lo'],t['hi'],t['signed'])==(paid,lower,upper,candidate)
                assert t['when']==(paid if candidate else None)
                pos=next((r['level']for r in done[i]if r['upper']!=INF),None)
                first=sum(d['ns']for d in done[i][:pos+1])if pos is not None else None
                idx=next((r['level']for r in done[i]if r['upper']==upper),None)if upper!=INF else None
                assert t['origin']==idx and t['first']==first
                if idx is not None:assert F(done[i][idx]['result']['ev'])*10**9>=lower
                step.update(first=first,origin=idx,pass2=candidate,total=paid,best_lo=lower,best_hi=upper)
            print(tier,len(files),proofs[tier],sum(v[-1]['pass2']for v in done.values()),round((NS()-begin)*1e-9,3),timestamp(),flush=True)
    save(f'proof/band-{label}-{levels}.gz',dict(tag=tag,label=label,tiers=levels,rows=[dict(i=i,rank=pool[i]['rank'],room=pool[i]['room'],old=pool[i]['old'],trials=done[i])for i in sorted(keys)]))
if __name__=='__main__':read_all(*sys.argv[1:])
