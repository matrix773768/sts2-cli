from base import *
from platform import platform,processor
from rules import roots,ident
def freeze():
    o=read(K/'open.json');m=read(KIT/'LOCK-TEMPLATE.json')
    assert o['branch']=='research/m1-rep-9d2a' and git('rev-parse','HEAD')==o['commit']
    z=read(K/'pilot/h5/cfg.json')
    g=guard(8e9)
    m.update(status='FROZEN',revision='r1',frozen_at=now())
    m['runtime'].update(git_commit=o['commit'],working_tree=o['branch'],engine_build='KERNEL2 h2 overlay v1 release 0.113.0',overlay=source(X),
        rules_sources_and_hashes=['open.json/rules',hashfile(K/'open.json')],binary_and_weights={k:read(K/f'build/{k}/meta.json')['binary']for k in ('v1','f1','s2')}|dict(weights=o['weights']),machine=[platform(),processor(),os.cpu_count(),33974177792,g])
    m['contract'].update(native_starter_audit='pilot/native/[0-7].gz; S5 D4 B1 AscendersBane1 BurningBlood',native_hp_for_baseline=64,chance_kernel_and_visibility='ideal uniform independent rule draws, exclude earlier HP, observe before choice, public intents only; no PRNG prediction',encounter_weights_source='per encounter conditional, descriptive macro only')
    m['pilot'].update(first_encounter_and_reason=o['first'],opening_manifest=source(K/'design'),tier_evidence=['pilot/t1','pilot/multi','pilot/a3','pilot/slime.txt','pilot/deep.txt','pilot/h5'],supported_mechanics=o['ids'],forecast='S-M-L 53 equality candidates, cold 1e3..1.5e5 states. L+ status draw: D10 one entrance 839310 states, 291M visits, residual 196939/2^34. Try deeper and sharpen. 32 P/W=0.76MB compressed, forecast <1GB, shards reserve 8GB.')
    m['proof'].update(state_key='type, live HP, vulnerable, phase, str, debuff, guard, hidden bag counts, X total, remaining turns, hand/energy/block at observations',chance_mass_check='combination count, physical and repeated single draws, conditional intent sum',equality_method='integer common denominator + unpruned + Python lower and strategy reconstruction; X outward 2^-34 with constructive tail only',depth_schedule='1..first all-equal by encounter + first per entrance. Slimes all entries D4..6, adaptive D7+ with cumulative smaller intervals and deeper sentinel. No equality claim from rounding.',resource_limits_per_shard='8 million cached predeal rows per slime shard, then valid fallback; project 32GB incl OS, native, second checker, variable precision; disk reserve 8GB + floor',independent_reader='Python unbounded-integer turn lower, physical deal check and Fraction witness; full action reference first encounter')
    m['evaluation'].update(P=z[0],W=z[1],independent_seeds='sample1.py SHA256 domains, fixed design/ files, no future filters',trajectory_panel='974 distinct pairs and 725 native starters, 38 exhaustive first hands, 28 separate timing roots',sampling_weights='equal encounter reporting, 120 or 126 uniform balanced by observable entry incl ordered HP, slimes 128 iid uniform seed; 5000 stratified pair bootstrap. keep deaths.',timing_repeats_and_order='single-worker warm, rotating 3 arms >=3 rounds, sum CPU and paired root times; micro batch >=5',workers='timing serial; analysis independent concurrent shards',native_differential_plan='fresh native tapes each pair, separate random native and dedicated full witness, exhaust all legal first segments for Fuzzy')
    m['root_mass']={ident(a):str(b)for i in range(8)for a,b in roots(i)}
    b=raw(m);print(put(K/'lock.json',b),now())
    with (D/'LOCK.json').open('xb')as f:f.write(b)
if __name__=='__main__':freeze()
