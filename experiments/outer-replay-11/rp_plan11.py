"""No new world may be recovered before this immutable plan is published."""
from rp_roots11 import *
from rp_native11 import phasefile
from rp_plan9 import old_domains
from rp_fit11 import FIT,WEIGHTS
from stats11 import SEQUENCE,SEED,B
RULES=dict(worlds=36,phases={'A':8,'B':8},prefix=4,fit=FIT,sequence=[list(a) for a in SEQUENCE],
    discovery='own fold only. validation on opposite full N8, average both directions',
    primary='complete worlds, separate enemy choices, both directions positive and paired lower bound >0, min 24',
    target='normal maximum HP pre-trigger minus settled HP, no active potion; positive control minus candidate',
    tie='lexicographic exact minimum, sensitivity uniform over winning combinations, recursively for G',
    assignment='cycle 123212, eleven-act fallback and eleven-window min, eleven-regional one each local tier',
    sample='576 ordered Latin squares and 28 pairs averaged after valuation; alternate fixed lottery per seed',
    optional='four lowest prefix11 hashes among accepted worlds for G8. True prefix failures separate',
    model='RP9 V7 / M999-N, and two matched V7 readout fits on RP10 only. M and X each run, then average',
    arms=['M8','X8','M2','L8','R8','S25','S50','S75','history','skip','random'],
    exploratory='joint equal raw losses; 1/2/4/8 prefixes; proportional death differences; all complete single queries',
    cases='directed i,action,j,action, third averaged. A strict opposite signs, min absolute, seed then tuple then enemy, first five distinct sources; B validation',
    regress='same act centered n/5; also partial out within-act floor, residual benefit X over M; stratified PCG64, filter both-fold dead separately',
    boot=dict(seed=SEED,draws=B,sort='numeric world',quantiles=[.025,.975]),
    prior='RP10 development only. All RP11 readouts historical after close',
    cutoff=CUTOFF.isoformat(),end=END.isoformat(),reserve=SAFE,cap=CAP,early=FLOOR,hard=100000000000,
    budget='old pilot end-to-end, estimated 16 FULL/s. 76288 at 16 costs 4768s. 42 main would take 5376s before setup.',
    engine='Ironclad A10 v0.113.0 B2-NBC O96-SF8 stage8b')

def allocation():
    prior,enc=old_domains()
    p=fast(PR/'config.json');old=fast(TEN/'results/config.json')
    known=prior+p['canon']
    assert old['historical']['hash']==sig(known) and old['historical']['enc_hash']==sig(enc)
    known+=old['canon']
    assert len(known)==804 and set(PILOTS)<={t['seed'] for t in known}
    seeds=[1930000000+int(sig(['eleven',HEAD,'held',j]),16)%18000000 for j in range(RULES['worlds'])]
    fresh=list(map(identity,seeds))
    for name in ('seed','canon','low32','master'):
        code={v[name] for v in fresh}
        assert len(code)==len(seeds) and not code&{v[name] for v in known+enc}
    assert p['policy']==old['policy']==sha(POLICY)
    f=phasefile('PN');obs=fast(f)
    assert obs['complete'] and obs['scheduled']==obs['processed']==2048
    assert all(fast(open_pin(r))['ok'] for r in obs['refs'])
    pilot=dict(receipt=pin(f),seconds=obs['finished']-obs['at'],n=obs['scheduled'],
          bytes=sum(t.stat().st_size for t in (JOB/'samples/PN').glob('*/*') if t.is_file()))
    return dict(head=HEAD,policy=sha(POLICY),identity=FIX,frozen=sha(CONTRACT),pilot=pilot,
      order={'held':seeds},canon=fresh,rules=RULES,base=pin(TENTH/'closed.json'),weights=pin(WEIGHTS),
      historical=dict(count=len(known),hash=sig(known),encoder=len(enc),enc_hash=sig(enc)),
      prior=pin(JOB/'previous.json'),backend=pin(JOB/ST8/'backend.json'),
      scripts={k:sha(HERE/k) for k in ('domain11.py','rp11_reference.py','rp_roots11.py','rp_locks11.py','rp_native11.py','rp_plan11.py','rules11.py','stats11.py','rp_fit11.py')})

if __name__=='__main__':
    gate(800000000)
    assert not lockfile('held').exists()
    plan=allocation()
    if not PLAN.exists():
        assert not (SOURCE/'held').exists()
        assert (CUTOFF-now()).total_seconds()>4768+210
        print(put5(PLAN,dict(plan,when=now().isoformat())),flush=True)
    assert dict(read(PLAN),when=None)==dict(plan,when=None)
    print('assigned',len(plan['canon']),sig(plan['rules']),flush=True)
    write_roots('held',plan['order']['held'],int(sys.argv[1]),3)
