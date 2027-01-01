from f9 import *
import families9 as dev
from supply9 import strata,EXE
MAIN=strata(16,4,2,4)
def rank():
    base=verify('BASE')
    inputs=[E/k for k in ('f9.py','host9.py','build9.py','draw9.rs','supply9.py','demand9.py','lock_f9.py','families9.py','local_f9.py')]
    rules=ROOT/'sts2-assets/experiment-logs/combat-por-2/run01/build/guarded/simulation/crates'
    files=[rules/'sts2-content/src/monsters'/(n+'.rs')for n in ('act1_underdocks','act1_overgrowth','act2_hive')]
    files.extend([rules/'sts2-content/src/ascension_scaling.rs',rules/'sts2-core/src/hooks.rs',rules/'sts2-core/src/combat_loop.rs'])
    log(W/'cases.json',dev.panel())
    assert len(rows(D/'CONTROL.csv'))==8
    pin('RANK',dict(draw=MAIN,budget='Matched F8 unbounded on 192, 6000 online, 40000 side. Fallback Fast fixed, Plan incumbent for Joint. Unsupported E carries E0 with actual score.',
      choice='Rich first 16, second 4, far 2, active 4. 24 historic pilot MAE .0334 vs .0383 with 10/3, same 12/16 full support. No tuning on 96 or new suits.',
      e='locked public cycles and two threshold gates. First observed at start of first complete hand after current. Diagnostic E comparison at D0E0 nominee, fixed T, 16 paired tickets. Report absolute error of conditional mean by at-risk root, target slot and hand 2..4, nested equal weights. Repeat by public strata. Exclude terminal or missing opportunities, report death cancellation separately. High pressure >=15, quiet=0. Also stratify attack and shields.',
      goals='240/256 46/52 .40, D1K .16, R11 .25 and at most 9 ge3, E mean -20%. F8 indexed phase groups, no threshold changes.',
      transfers='All 96. Preserve seven-place candidate tie rule and F8 matching anchors. Use F8 physical T ticket mapping 16, re-execute all nominations or reuse identical recorded tapes and independently reobserve every one. All roots equally, bootstrap 10000 donors seed 835122. Additional ordinary-grid controls use same F8 bounds.',
      windows='Historical all and 4 new suites x32, binary candidate gap cost plain less alternative, 1e-8 tie, 3 kinds of label permutations. Full precision independent reader. Uniform 2,3,4,5,6,8,12 budgets, match measured wall by pooled task not by individual case.'),
      inputs+files+[EXE,W/'src/q3.rs',D/'SAMPLE.csv',D/'CONTROL.csv',D/'BASE.json',W/'cases.json',W/'dev.gz',V/'RANK.json',V/'PAIRS.json'])
    print('rank locked')
if __name__=='__main__':rank()
