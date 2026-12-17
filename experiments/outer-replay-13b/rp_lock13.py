"""Outcome-free tier selection from local pilots and precommitted resource assumptions."""
from lab13b import *
from rp_sources13 import partition
from rp_native12 import done,files
from reference.replay13b_check import budget,TIERS
import math
def lock():
    assert not RULE.exists() and not (JOB/'origins/train').exists()
    assert not any((JOB/'samples'/k).exists() for k in ['K1','A','B','TA','TB'])
    assert partition()==read(PLAN)
    # Keep all simultaneously visible fixed costs and in-flight reservations separate from the per-fight estimate.
    rates={}
    src=fast(JOB/'origins/pilot/manifest.json.gz')['stats']
    roots=fast(JOB/'library/pilot.json.gz')['stats']
    assert roots['counts']['accepted']==852 and src['n']==96
    t,=list((JOB/'tasks').glob('rp_fights13-*'))
    lines=next(t.glob('*.log')).read_text('utf8').splitlines()
    for g in ['PN','PS','PT']:
        z=fast(done(g));tot=z['total']
        assert z['complete'] and tot['battles']==z['scheduled'] and z['lock']==pin(files(g))
        a=[l.split() for l in lines if l.startswith(g+' ') and len(l.split())==9 and int(l.split()[4])]
        warm=(int(a[-1][4])-int(a[0][4]))/(float(a[-1][6])-float(a[0][6]))
        rates[g]=dict(n=tot['battles'],full_seconds=z['wall'],cold_rate=tot['battles']/z['wall'],
                      steady=warm,raw_bytes_per_fight=tot['physical']/tot['battles'],receipt=pin(done(g)))
    eager=read(JOB/'pilot-gpu.json')
    bench=read(JOB/'pilot-replay.json')
    assert bench['hash']==eager['hash'] and bench['steps']==640
    used=math.ceil(max(time.time()-START.timestamp(),time.monotonic()-read(JOB/'start.json')['mono']))
    free=gate(2500000000)
    fixed=dict(inflight=2.3,trajectories=1.3,weights_and_indexes=.9,temporary_and_slack=1.0)
    # Worker startup is charged in fixed wall cost. No first-batch peak extrapolation.
    estimates={}
    for level in TIERS:
        count=dict(L=1568,M=790,S=0,D=0)[level]
        overhead=dict(natural_and_index=int(count*1.02),recover=int(count*.36),
                     workers_cold_tail=160,packing_io=180,other=90)
        rates_arg=dict(train_fps=20.5,single_fps=21.,triple_fps=18.,step_s=.023,overhead_s=sum(overhead.values()),
            used_s=used,seal_s=1260,free_gb=free/1e9,fixed_gb=sum(fixed.values()),kb_per_fight=70)
        assert all(rates_arg[k]<rates[g]['steady'] for k,g in zip(['train_fps','single_fps','triple_fps'],['PN','PS','PT']))
        assert max(bench['seconds_per_step'][1:])<rates_arg['step_s']
        cost=budget(level,**rates_arg)
        cost['sources']=count
        cost['margin_s']=round(10800-cost['total_s'],1)
        cost['credible']=cost['feasible'] and cost['margin_s']>=300 and count*roots['counts']['accepted']/96>=1.08*(TIERS[level][0]-11996)
        print(cost,flush=True)
        estimates[level]=dict(cost=cost,args=rates_arg,overhead=overhead)
    tier=next(level for level in TIERS if estimates[level]['cost']['credible'])
    hi,s,t,steps=TIERS[tier]
    choice=estimates[tier]['cost']
    sizes=[i//4 for i in choice['labels']]
    assert sizes[-1]==hi
    cfg=dict(head=HEAD,tier=tier,sizes=sizes,budget=estimates,free_at_lock=free,fixed=fixed,
       pilot=dict(natural=src,recovery=roots,rates=rates,gpu=eager,replay=bench),
       parallel='Held/triple origins and independent second readout overlap fitting. Audit on production path always includes FULL. Final reserve 1260 s.',
       count=dict(train=choice['sources'],held=s,transfer=t),limits=dict(train=None),steps=steps,
       train='Natural K1. First eligible hashed world round excluding old and dev input. Merge before stratified exact prefixes. No replacement after missing.',
       fit=dict(recipe=fast(OLD12/'model/information.json.gz')['training'],steps=4499,reset='RP9 V7',checkpoint='last only',
                graph='forward and backward only, norm clipping and AdamW unchanged; same for every size'),
       plan=pin(PLAN),policy=sha(POLICY),reference={x.name:sha(x) for x in (HERE/'reference').glob('*') if x.is_file()},
       scripts={p.name:sha(p) for p in HERE.glob('*.py')},legacy=pin(OLD12/'closed.json'),
       phases=['PN','PS','PT']+(['K1'] if hi>11996 else [])+['A','B','TA','TB'],
       statistical=dict(primary='MSE[k-1] minus MSE[k] using cross products A and B; equivalent midpoint correction',
         rule='All phases complete; full nested prefixes and >=95% high; absolute >=64 worlds and >=16/act; both fold ordinary errors improve; lower bound >0',
         secondary='X smaller loss minus X larger loss, encounter-specific. G prefixes. Ties first path; pair ties half.',
         keys='rp13b/phase/physical id/collision retry with actor and engine checks. Four keys per observation fold.',
         resample='Integer world ascending PCG64(130013) choice 10000xN replace, .025,.975. Equal enemy, init, action, world.',
         missing='Any failed locked question removes its whole original world. No replacements or count adjustment by score.',
         distances='All pairs. Also cross-fit abs gap >15 on one 4-key fold and score other, exchange. Public equivalence class sensitivity.',
         training_balance='source, act, region, (floor-1)//4, enemy tier. Interleave fractional midpoints from a single ordered list.',
         test='Alternating act, every two slots alternate early/late. RP11 transfer. No third-act confirmation.'),
       locked=now().isoformat(),cutoff=CUTOFF.isoformat(),end=END.isoformat())
    print('tier',tier,put5(RULE,cfg),flush=True)
if __name__=='__main__':lock()
