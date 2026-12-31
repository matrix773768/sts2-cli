"""Matched build ledger. Historical P estimates and full-policy prices are different estimands."""
from lab import *
decks=[0,1,3,4,6,7,9,10,12]
zones=[2,3]
matches=[(0,4,3),(0,6,1),(1,10,7),(1,10,9),(1,12,7)]
def key(i,a):return R.parent/f'sts2-assets/experiment-logs/combat-optimal-3/run01/results/gap/{i}-{a:02}.gz'
def register():
    lock('LOCK-APP',dict(transfer=zones,decks=decks,matches=matches,
         split='OP3 Seapunk weak and Shrinker weak, all 3 HP each. 2 histories x 2 bases (D0 and H) x R/P, V/H, also R/H after H. Earlier Fuzzy H/HH/HR calibration, Mawler diagnostics excluded. No residual filtering. App data stay outside engineering development.',
         question='Does T lose relative advantages that P failed to realize? C21 (12 future, first 2 true supplies, 1 physical bonus draw hand) vs T confirm1 v30/G1 over hist mathematical distribution. C33 high precision and C20 without trigger, C00, B21 as diagnostics. Deterministic actor and full public conditional rechoice. Actual P paired clusters and exact conditional gaps reported separately. Report R per build, skip margins and flips, mean abs D equal matches. Need abs D reduction >=0.20 with target mean R down, partner <=+0.10. Baseline <0.2: headroom only.',
         evidence='T through actual v30 binary on gate-passing normal weak controlled fixtures. Compare native replays. Full reach if affordable, else match public segment prices for all openings, name gaps. Keep all rows. Do not extrapolate to H2. P 9999 bootstrap clusters. T and C scores over original HP law, exact integral T after separate reader. C float all paths with positive residual explicitly unresolved. Decision on the observed contrast only.',
         budget='4 concurrent serial actors maximum in the T graph queue. Start with complete two-enemy grid. Resume on interruptions. Reassess if projected completion beyond 08:00 local, protect at least 90 min review. No early selection by result. Historical P first. Exact readback of principal examples; require passing whole-grid reader for strong T claim.'),
         [W/'dev1.exe',OLD/'front.rs',*[key(i,a)for i in zones for a in decks],R/'docs/combat-optimal-3/ROOTS.csv',R.parent/'sts2-assets/experiment-logs/combat-tree-10/run01/freeze.json'])
def historic(i,a):
    obs=[x for x in json.load(gzip.open(key(i,a)))if x['arm']=='P']
    assert all(x['win']and all(v['resolved']and F(v['lo'])==F(v['hi']) for v in x['log'])for x in obs)
    assert len({x['master']for x in obs})==len(obs)
    def gap(x):return sum(F(r['lo'])for r in x['log'])
    return [(x['master'],x['root'],x['loss'],float(gap(x)))for x in obs]
def first():
    matrix=[]
    for i,ls in [(0,[1,7,10]),*((k,decks)for k in zones)]:
        for a in ls:
            v=historic(i,a)
            for j,(master,root,paid,gap)in enumerate(v):
                matrix.append(dict(i=i,a=a,j=j,master=master,root=root,paid=paid,gap=gap))
            print('P',i,a,len(v),round(statistics.mean(x[2]for x in v),5),round(statistics.mean(x[3]for x in v),5))
    save(W/'oldP.csv',matrix)
    data=[]
    for i in zones:
        for base,l,r in matches:
            x,y=historic(i,l),historic(i,r)
            assert [z[:2]for z in x]==[z[:2]for z in y]
            data.append(dict(i=i,base=base,a=l,b=r,pairs=len(x),actual_b_minus_a=statistics.mean(v[2]-u[2]for u,v in zip(x,y)),path_D=statistics.mean(u[3]-v[3]for u,v in zip(x,y))))
    save(D/'OLDP.csv',data)
    print(data)
if __name__=='__main__':globals()[sys.argv[1]]()
