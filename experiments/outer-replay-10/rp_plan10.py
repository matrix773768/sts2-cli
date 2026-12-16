"""Freeze the set, sample size, and readout before sourcing any confirmation tape."""
from rp_roots10 import *
from rp_native10 import phasefile
from rp_plan9 import old_domains
from rp_labs import FIX as FROZEN

RULES=dict(worlds=24,phases=dict(A=8,B=8,HA=4,HB=4),H_count=2,extended=2,
    primary='M999-N',models=list(ARMS),runs=list(RUNS),target='normal full HP net loss on terminal only',
    main='D1 cost minus D3 cost; both positive by fold and positive lower world CI',
    secondary='G minus X chosen on opposite N fold, average of A and B',
    discovery=[1,2,4,8][:4],near=EPS,jitter=list(NOISE),jitter_n=DRAWS,noise_seed=109701,
    jitter_scale='H train RMS floor 20 for both H nets; same formula on N train values for V7',
    shared_noise='same exact public build, task and draw across horizons; independent standard normals',
    ties='lexicographic; sensitivity split at every reached decision including D2 and G',
    intervals='10000 paired whole worlds with replacement, RNG=71027, empirical percentiles',
    assignment='one same-act triple; preferred acts cycle 1,2,3,2,1,2; absent fallback ten-act hash; ten-window hash',
    roster='one per local tier, each 1/3 by risk7-allocation hash with tree10-regional',
    Hsubset='first H_count windows by H10 hash; both enemies, independent keys',
    long_subset='first extended eligible by long10; same start and menus, only locked endpoints get measured',
    audit='no skip padding or physical reuse. Both N folds complete at all 84 nodes else exclude question',
    secondary_roots='no replacement for failure or attrition. No fit or deployment. P1 only within safety limits.',
    budget='120 min from 19:32:47 +08, last dispatch 21:08:47. Stop before free minus reserves <=110 GB.',
    engine='Ironclad A10 v0.113.0 B2-NBC O96-SF8 stage8b frozen',role_after_read='historical only')

def pilot_stats():
    out={}
    for g in ('PN','HP'):
        f=phasefile(g)
        c=fast(f)
        audits=[fast(open_pin(v)) for v in c['refs']]
        assert all(x['ok'] for x in audits) and c['lock']==pin(lockfile('pilot'))
        count=sum(x['total']['battles'] for x in audits)
        sec=c['finished']-c['at']
        assert count==c['processed']==c['scheduled']
        size=sum(t.stat().st_size for t in (JOB/'samples'/g).glob('*/*') if t.is_file())
        out[g]=dict(receipt=pin(f),calls=count,seconds=sec,speed=count/sec,bytes=size)
    return out

def allocation():
    prior,enc=old_domains()
    p=fast(PR/'config.json')
    assert p['historical']['hash']==sig(prior)
    known=prior+p['canon']
    assert len(known)==780
    seeds=[1690000000+int(sig(['three10',HEAD,'held',j]),16)%30000000 for j in range(RULES['worlds'])]
    fresh=list(map(identity,seeds))
    for name in ('seed','canon','low32','master'):
        keys={v[name] for v in fresh}
        assert len(keys)==len(fresh) and not keys & {v[name] for v in known+enc}
    assert set(PILOTS)<={v['seed'] for v in known}
    assert p['policy']==sha(POLICY)
    return dict(head=HEAD,policy=sha(POLICY),identity=FROZEN,frozen=sha(CONTRACT),
      order={'held':seeds},canon=fresh,rules=RULES,base=pin(NINTH/'closed.json'),
      historical=dict(count=len(known),hash=sig(known),encoder=len(enc),enc_hash=sig(enc)),
      pilot=pilot_stats(),prior=pin(JOB/'previous.json'),backend=pin(JOB/ST8/'backend.json'),
      scripts={k:sha(HERE/k) for k in ('tree10.py','rp10_reference.py','rp_roots10.py','rp_locks10.py','rp_native10.py','rp_plan10.py')})

if __name__=='__main__':
    gate(2200000000)
    assert not lockfile('held').exists()
    plan=allocation()
    if not PLAN.exists():
        assert not (SOURCE/'held').exists()
        print(put5(PLAN,dict(plan,when=now().isoformat())),flush=True)
    assert dict(read(PLAN),when=None)==dict(plan,when=None)
    print('assigned',len(plan['canon']),sig(plan['rules']),flush=True)
    write_roots('held',plan['order']['held'],int(sys.argv[1]),5)
