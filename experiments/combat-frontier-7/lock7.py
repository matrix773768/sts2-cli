"""One prospective lock for the same-entrance test and the prespecified sampling check."""
from hub7 import *
import f7_pilot,archive7,delivery7
from f7_projector import version
from scores7 import HARD
def freeze(reps='4'):
    ensureprep()
    assert not (D/'FROZEN.json').exists()
    archive7.inputs()
    for k in ('SOURCES','PHASE1','PHASE2_DEV','PHASE3A','PHASE3B','PHASE4A','PHASE4B','RESOURCE_SIGNAL','CROSSOVER','INTERRUPT'):
        checkpins(k)
    roster=[r for r in split('reserve7')if r['occ']==1]
    selected=[r for r in roster if r['cell']in HARD]
    people={r['donor']for r in roster}
    assert len(roster)==337 and len(selected)==157 and len(people)==52
    assert len({(r['donor'],r['cell'])for r in roster})==len(roster)
    for k in ('dev','reg'):assert people.isdisjoint(r['donor'] for r in split(k))
    assert len({r['cell']for r in roster})==8 and len({r['donor']for r in selected})==52
    primary=f7_pilot.ORDER.split(',')
    streams=list(range(1,int(reps)+1));assert 1<=len(streams)<=4
    replicate=['Fast','Plan','Uniform']
    more=['P','T']+[m+str(i)for i in streams for m in replicate]
    candidate='Plan'
    pairs=[('Fast','P'),('Fast','T'),('Fast','N'),('Plan','P'),('Plan','T'),('Plan','Fast'),
           ('Plan','Uniform'),('Plan','More'),('Plan','Blind'),('Plan','Gap'),('Plan','N'),
           ('Plan','Extra'),('Fast','C'),('Extra','Fast'),('Uniform','Fast'),('More','Fast'),
           ('N','P'),('C','P'),('T','P')]
    kinds={m:version(m)for m in primary+more if m not in ('P','T')}
    variants={m:delivery7.expand(m)for m in kinds if m not in ('C','N')}
    assert all(kinds[k]==(version(v)|({'forecast_guard':True}if k.startswith('Plan')else{}))for k,v in variants.items())
    extras=[D/(k+'.csv')for k in ('BENCH_CLOCKS','BENCH_TUNE','DEV_PAIRED','REBUILT','MARGINAL','SIGNAL','PHASE','FOUR_WAYS','LOCAL','DEPLOYED')]
    extras.extend([H/'client2.json',H/'jobs/phaseVerify_0_0.json',H/'jobs/extraVerify_0_0.json',D/'INTERRUPT.json'])
    extras += [H/'client.json',H/'build/quick1/pin.json',H/'clean/cold7/pin.json',H/'domains.json',
             H/'jobs/benchFull_0_0.json',H/'jobs/redG.json',L/'combat-tree-10/run01/freeze.json']
    for p in extras:assert p.is_file(),p
    plan=dict(scope='Historical TREE8 dev, first fight per donor and act-room. F7 tuning isolation only. No world filtering after the split.',
        baseline=BASE,benchmark='P W-safe@192, real T TREE10 dual. N frozen F6 configuration, C P-compat.',p=PC,
        primary=candidate,arms=primary,primaryControl='Uniform',cells=Counter(r['cell']for r in roster),
        assumptions='Fast fixed 384-edge 4 + 6 search. Plan adds targeted mixed evidence to the same configuration. Uniform shares the uncertainty rule but disables the resource hint and spreads the added samples over all eligible candidates.',
        random='Realized historical world retained. Internal stream 0 fixed across default arms. Same candidate-independent virtual roots. Two builds reverse each case/arm order. No winner selected over seeds.',
        primarySample='157 paired fixed fights from 52 donors, four hard cells. All other comparisons and mechanism analyses secondary.',
        pairs=pairs,variants=variants,versions=kinds,rounds=['final','cold'],builds=['quick1','cold7'],review='nativeFinal',
        projection='Plan and its repeats additionally use f7_projector, skipping the hand demand estimate when a first valid sample includes active enemy HP at least 1000000. Native evidence retained.',
        bootstrap=dict(draws=30000,seed=710065),
        score='Settlement HP, death zero, paired within donor-cell then donor then equal quarters. Win indicator same method. Full donor clusters with replacement, percentile .025 and .975. Count and omit draws missing any hard cell. Remove the largest positive weighted HP contributor using original denominators, then renormalize.',
        proof='No overrides, no technical or unsettled omission. A failed check suspends affected result. Preserve initial failure and label any engineering reruns. Scoring requires all outcomes on two orders equal, FULL proof per distinct physical action tape per entry plus per-configuration validation.',
        timing='One online fight at a time. Warm residents, rotation then reversed, no other heavy experiment. Include all online work. P/T whole, others wall including setup and return. Report both runs pooled and separate, no trimming. Load, build, persistence and replay separately. Nearest-rank P95. Maximum single fight multiple matched by order.',
        criteria=dict(engine='rebuild, compatible switch, eight cell execution, no leaks or failures',
            fast='HP >= P and win >= P on four cells; pooled all-entrance total time <= T. Also report hard-only time.',
            synergy='Plan minus Uniform on hard fights, paired HP 95% lower endpoint > 0, win difference >= 0, total time ratio in [0.9,1.1] on these fights and an observed two-way effect. Report Plan minus Fast. More and Blind and Gap are diagnostic only.',
            challenge='Primary Plan minus T, gain >= 1.0 and win difference >= 0. Practical bound: maximum individual clock vs P <= 20 across matched orders. Include auxiliary results explicitly. No substitution.'),
        supplementary='Same 157 hard entrances, additional prespecified internal streams. Separate sensitivity only. Aggregate stream 0 and these, average inside donor-cell. No new independent donors or battles. P and T rerun once on both orders. Never pool these timing repeats as independent votes.',
        streams=streams,replicate=replicate,otherArms=more,otherPairs=[(m,n)for m,n in pairs if m in replicate and n in replicate+['P','T']],
        moreRuns=['robust','crobust'],reviewExtra='nativeExtra',
        followup='Explanatory only, after the matched clocks. At first actual action disagreement, compare just one action then common Fast on 48 fresh pairs (family 57). Begin with P wins lost by Fast, then T wins lost by Plan, then Plan vs Fast and Plan vs Uniform, worst followed by best. Up to 24 distinct probes with time for replay. Explicit outcome conditioning, no contribution to acceptance or tuning.',
        exceptions='After lock: no algorithm changes, no resampling to improve a result. If resource protection prevents full auxiliary runs, retain partial evidence, no full robustness score. No natural games, no policy change.')
    pack('locked',roster);pack('safety',selected)
    stamp('FROZEN',plan,extras+[H/'locked.gz',H/'safety.gz'])
    print(state(),digest(D/'FROZEN.json'),plan['primary'],plan['cells'],more,flush=True)
if __name__=='__main__':freeze(*sys.argv[1:])
