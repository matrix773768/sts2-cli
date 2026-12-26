"""The only pre-freeze native query on new samples is D0 to fill enemy HP strata."""
from init2 import *
from time2 import order2
import build2
def screen2(name):
    seeds=iter(domain(name));lab=Probe('g3');selected=[];trace=[]
    try:
        for i in ORDER:
            layers=math1.HP[i];quota={hp:120//len(layers)for hp in layers}
            while any(quota.values()):
                s=next(seeds);inp=req(s,i,0)
                f,=lab(**inp)
                assert f['enc'][0]==IDS[i] and f['board']['hp']==64
                hp=tuple(e['hp']for e in f['board']['enemies'])
                key=hp+(0,)*(2-len(hp));keep=quota[key]>0
                trace.append([s,i,list(hp),keep])
                if keep:quota[key]-=1;selected.append(dict(master=s,enc=i,hp=list(hp)))
    finally:lab.close()
    assert len(selected)==len(set(r['master']for r in selected))==480
    selected.sort(key=lambda r:sha(f"cm2/order/{name}/{r['master']}".encode()))
    print(name,len(trace),len(selected),flush=True)
    save(f'screen-{name}.gz',trace)
    return selected
def buildcheck():
    tags=['w','wl','fast','big','proof','oracle']
    for tag in tags:
        p=Z2/'build'/tag
        v=read(p/'meta.json')
        assert build2.generate(v['opt'],v['limbs']).encode()==(p/'code.rs').read_bytes()
    return programs(tags)
def freeze():
    assert not (Z2/'freeze.json').exists()
    ini=opening2()
    assert parents()==ini['source_and_binary_sha256']
    assert not git('diff','--cached','--name-only')
    builds=buildcheck()
    for x in ('match1','verify2','check'):
        d=read(Z2/f'pilot/{x}.gz')
        assert not d['differences']and all('act'in y['answer'] for r in d['rows']for y in r['runs'].values())
    assert read(Z2/'qa/timing-w.gz')==read(Z2/'qa/timing-fast.gz')
    assert len(read(Z2/'qa/allpaths.gz'))==17 and len(read(Z2/'qa/q1.gz'))==28
    assert len(read(Z2/'selected.gz'))==768 and len(read(Z2/'inventory.gz'))==8192
    lists=screen2('primary');war=screen2('battle')
    assert not {x['master']for x in lists}&{x['master']for x in war}
    obj=read(KIT2/'LOCK-TEMPLATE.json')
    obj.update(ini);obj.update(phase='locked',initial=hashfile(Z2/'open.json'),freeze_time=now(),disk=safe(8e9),ram=ram())
    obj['primary'].update(limit=5000000,cap=300000,scope='post-natural opening, same s*2048+i, explicit add arrays',cells=list(CELLS))
    obj.update(pilot_costs=dict(elapsed=[7.923,6.046],peak_root=16699392,war_160_wall=17.39,war_160_bytes=1649944,peak_battle=50761728,
        pilot_160_cpu_seconds=[25.21875,8.75,25.171875],pilot_160_losses=[5775,5775,5721],files={p.name:hashfile(p)for p in (Z2/'pilot').glob('*.gz')}),
        tiers_by_stage=dict(root='L+',war='L+',panel='L+',cross='L+'),
        feasibility='W0+C about 2 s/32 master per repetition. 2 repeats 2 passes forecast 120 s total; 960 games per pair plus same-depth and R G6, cold readers, P, panel and cross comfortably feasible. P hot trial 4 FULL physical tapes. No partials on 128 equal-depth pilot. Per-stage prepare up to 8GB, 70GB free minimum.',
        resources=dict(workers=dict(primary=1,read=6,battle=8,P=4,panel=6,cross=6),rss_limits=dict(min_free=3800000000,process_review=3000000000),
          projected_bytes=8000000000,batch_limits=dict(primary=48,war=1,panel=128,cross=32)),
        source_and_binary_sha256=dict(source=src2(),programs=builds,parents=ini['source_and_binary_sha256']),
        fail_closed_cases='unmodeled or unsupported stays refused; pending Neow+Rage delayed until resolution, retain denial if concurrent Fan or Pain; limited four-enemy eligible algebra, fallback full math recursion',
        winner_from_dev=dict(tags=['fast','big'],baseline=['w','wl'],basis='Exact full decision reuse, guarded leaf memo, per-type multiplicities with direct pure transitions. Stage DP slower, reject.'),
        paired_repeats=2,max_nodes_memory_time='5M nodes 300k chance rows primary; 10M/500k cold unpruned; per quote 48k decision and 24k terminal cache insert cutoff; war 180 actions and stated per-depth quotas, no incomplete chance nodes or partial decisions',
        leaf_and_tie_contract='fixed W0 mode 3, strict improvement in legal order, full integer endpoints, root act and original class required',
        precision_and_bounds='8 limbs then 32 on width. Nonnegative lower cuts only. t=0 original approximate leaf to .001 and original integer probability scales, no value tolerance.',
        witness_checker='full Rust unpruned pick without proposed reuse, separate physical subset oracle and live g3 steps per root with full matched menu. Mathematical and native rule dependencies documented. Fresh replays every war and P.',
        plan_sha256=save('grid.json',lists),order_sha256=save('order.json',{k:list(order2(lists,k=='reverse'))for k in ['first','reverse']}),
        transfer_sha256=hashfile(Z2/'selected.gz'),inventory=hashfile(Z2/'inventory.gz'),battle_plan_sha256=save('battle.json',war),
        samples='34 layers per cohort: 120 Cubex, 120 Mawler, 6 each pair ordered Nibbit, 10 each Seapunk. Eligibility only until lock. Bind post-lock semantic input hash from frame and contract. Panel parent preselected 512+256. 32 per cross in order, first four also fanout.',
        cross=[['Headbutt','ShrugItOff','IronWave'],['BurningPact','FeelNoPainCard','Bludgeon'],['TwinStrike','Bash','RageCard'],['Bloodletting','ShrugItOff','IronWave']],
        cpu_calibration_and_depth_schedule=read(Z2/'war/pace5/start.json')['schedule'],
        policy='On first eligible nonsingleton where public HP in [low,high] and energy<=e, take first not-yet-used matching slot once. Three-ply node budget selected by Bloodletting presence. Same on panel. All other quotes use t=2 120000, t=1 300000 then 1800000, table cap 65000. Root quotas are separate.',
        secondary_analyses='PCG64 261202, 10000 paired master bootstrap within encounter, keep both decks. Same-donor DEV one row per donor. Separate CPU and loss, deaths, flips, potion use; P-Plus and W0-Plus, G6 R only. P anchor by physical replay, no private random flow.',
        fallback_rules='No substitution. Identical public input, ordered first/reverse fresh processes, full binding. Keep all failures. Independent 10k resampling. New samples required to reconfirm changes.',
        audit_and_resume='Hash atomic shards at publication, validate cold before seal, restart missing shards on identical lock only. No post-lock retuning.')
    assert all(v is not None for k,v in obj.items())
    print(save('freeze.json',obj),save(D2/'LOCK.json',obj),now())
if __name__=='__main__':freeze()
