"""One immutable launch decision. No scene in the two new arms is restored before this file."""
from env5 import *
PLAN={
    'transfer':dict(lo=1008,hi=1168,normal=64,weak=16,same=20,tickets=4,static=40,natural=16,native_price=24),
    'review':dict(lo=1168,hi=1280,normal=32,weak=12,same=12,tickets=4,static=24,natural=10,native_price=16)}
ARMS={'E':[0,58],'M':[5,50],'B':[6,50],'m':[7,50],'b':[8,50],'L':[5,58],'l':[7,58]}
MODELS=['a51','b51','a173','b173','standard','expensive']
def policy():
    refs={k:digest(OUT/f'weights/{k}/model.bin')for k in MODELS}
    for k in MODELS:assert get(f'weights/{k}/meta.json')['sha']==refs[k] and get(f'cold/cpu1/{k}.json')['negative']
    a=get('calib/pilot.gz')
    assert .9<a['avg']['N50']/a['avg']['E']<1.1
    assert digest(OUT/'native-registry.gz')=='343eda33a1cb56030d7a8700de13bacbbb1099e41a221bb0dd96bb33cb8cbd8f'
    rows=get('native-registry.gz')['rows']
    for k,w in PLAN.items():assert all(r['role']==k for r in rows[w['lo']:w['hi']])
    assert not any((OUT/f'prefix/{k}.gz').exists()for k in range(1008,1328))
    past=get(Z/'panel.gz')['items']
    field=[r for room,m in [('Normal',16),('Weak',4)]for r in [t for t in past if t['room']==room][:m]]
    import acquire
    t=acquire.base()
    view=t.access.load_dev()
    labels=t.get([r['rank']for r in field])
    assert all(t.key(r)==k['key']and t.donor(r)==k['donor']for r,k in zip(labels,field,strict=True))
    for r in labels:t.access.require_dev(view,r['entry'],r['donor'])
    assert len(labels)==20 and len({r['donor'] for r in labels})==20
    return dict(at=now(),tier='L+',fresh=PLAN,arms=ARMS,trained=refs,order=MODELS,
        integrity={str(f.relative_to(OUT)):digest(f)for f in [OUT/'native-registry.gz',OUT/'math/net3/serve.exe',OUT/'native/live1/nnue5.exe',
        OUT/'calib/pilot.gz',OUT/'origin.json',OUT/'data/maths/parts.json',OUT/'data/nat2/parts.json']},
        code={f.name:digest(f)for f in sorted(HOME.iterdir())if f.suffix in ('.rs','.py')},
        sources='NN2 fit and n5 indices 48:480. Tune NN2/tune and 0:48 only. All fit menu rows equal conditional tickets. Fit support for mechanism groups before transfer outcomes.',
        selection='Take epoch 16 at seeds 51 and 173 with equal vote in report. No checkpoints or tuning after lock. Deep 751 vs ordinary 751 restricted to training games 0:480 in the seeded shuffle; additional diagnostic.',
        native='Live1 greedy N. Matched first action H/h then N, or continuous M/m and B/b. Pair original stream and one new independent external condition. Entry sorted before outcomes via realfight5.pick, cycle Boss Elite Normal Normal Weak low, one per world per act. After missing: no replacements.',
        ranking='Math selection via calibrate5.choose over admitted public Normal/Weak by split. All initial menus and up to 3 next phases with 32 tickets, cap 24. Native same entry ordering as realfight5.pick per act, opening and second turn when available. Cap 12; 24 tickets. Reference minimises fee+suffix+128*death on half, score on other half; swap. Strict >5 extra paid, death discordance separately, unpenalized paid comparisons on paired common survivors only for actual fights. First stable tie, hit@k includes tied optima. G1 on its own domain only; N on native. Identity masked at inference. Extra exploratory binary interactions: for each terminal-free candidate at least one absent training pair of bits with both marginals seen; if sparse report triples separately, require all pairs present. Never inspect future for selection.',
        allocation='First static Normal openings in same predeclared order. Live E58 vs M50 and B50 and M58, swap leaves on E58 trajectory and recompute bottom up. Rank primary by G1 32-ticket same-policy continuations, include root extras. Count partial mass only once. Same budget source and real redraw. G1 only and deep labels are diagnostics.',
        games='Primary E58 minus M50 cumulative paid on Normal, split then combined; independent worlds, 4 paired streams using number(external-math5,entry,j), equal first within world then seeds, speed wall median p95 worst. 10k paired cluster draws. Weak stability separate. Calibrated mean +-10%, outside means no equal-time claim. Extra L/l same 58 on prefix and G1 direct. No time-based action or ticket changes.',
        full_dev=dict(only='Historical TREE-2 DEV transfer reused only as diagnostic, no new independent status; first 16 Normal + 4 Weak. FULL P and r same physical run. Aggregate first trial, keep repeats for max 20 check.',keys=t.info(labels),control='P r G1 E58 M50 B50 seed51'),
        disposition='All failures explicit, preserve scheduled denominators. No replacement by success. Unavailable label blocks whole root. Invalid, overflows, caps and no playable successors unresolved. Native rule deny list at entry, scripted N fallback recorded per decision. Separate repeats and original. No holdout-based repair or extension.')
if __name__=='__main__':
    print(save('lock.json',policy()))
