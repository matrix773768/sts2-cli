"""Last, one-shot decision lock. Historical DEV only, no adaptation on these outcomes."""
from lab12 import *
def score(label):
    manifest=read(W/f'matches/{label}/order.json')
    timing={m:sum(x[-1][2]for x in manifest['order']if x[1]<8 and x[2]==m)for m in manifest['arms']}
    assert len(list((W/f'cold/{label}').glob('*')))==16
    return timing
def run():
    guard()
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=E,text=True).strip()==HEAD
    assert check_split()==read(W/'start.json')['split']
    for k,v in read(W/'training.json')['inputs'].items():assert digest(ROOT/k)==v
    assert len(read(W/'pilot/prior_all.gz'))==56
    paths=['review/'+p for p in 'rejections.json relations.gz diagnostics.json variance.json ledger.gz transfer.gz bindings.gz chance.gz evidence.gz p4_scores.gz rectangles.gz law.gz training.json families.gz'.split()]
    paths+=['reference.json','history.json','trace/uses.gz','offline/w.gz','evidence/beta.json']
    tests={f:digest(W/f)for f in paths}
    weights={r['run']:r['weights_sha256']for r in read(W/'review/training.json')}
    for name,h in weights.items():assert digest(W/f'models/{name}/value.pt')==h
    panels={g:{r['id']:[r['donor'],r['cell']]for r,b in read(W/f'panels/{g}.gz')}for g in ['hard','short']}
    assert len(panels['hard'])==154 and len({d for d,c in panels['hard'].values()})==51 and len(panels['short'])==64
    fixed={};old_refs={}
    for f in sorted((old.W/'fixed').glob('*.gz')):
        x=read(f);r=x['r']
        assert r['split']=='fixed'and r['donor']not in {d for d,c in panels['hard'].values()}
        fixed[x['t']['root']]=[r['donor'],r['cell']]
        old_refs[f.name]=digest(f)
    assert len(fixed)==96
    timings={label:score(label)for label in ('timings','pricepilot')}
    t=timings['pricepilot']
    extra=[min([m for m in t if m.startswith('Extra')],key=lambda m:abs(t[m]/t[v]-1))for v in ('B12','E12')]
    assert extra==['Extra2','Extra12']
    arms={'hard':['P','T','Plan','Compat','F11KB','K0','KA','B12','E12',*extra,'PNew12','PlanAll12'],
          'short':['P','T','Plan','Compat','B12','E12','PNew12','PlanAll12']}
    code={p.name:digest(p)for p in sorted(E.iterdir())if p.suffix in ['.py','.rs']}
    lock('confirmed',dict(**panels,fixed=fixed,arms=arms,code=code,weights=weights,dev=tests,timings=timings,extra=extra,
         pilot='Nearest active runtime relative to B12 or E12 on hard subset of expanded pricepilot. Include initialization separately. No change after first result.',
         versions=dict(start=digest(W/'start.json'),training=digest(W/'training.json'),historical_fixed=old_refs,
               panels={p.name:digest(p)for p in (W/'panels').glob('*.gz')}),
         anchor=120,proof='Native FULL discrete equality incl actions, targets and settlement. FP32 .0002 HP. All invalidated comparisons quarantined then rerun. No deletion. No post hoc substitutions.',
         design='10000 paired donor bootstrap indices PCG64 seed 12021, redraw empty four-cell estimates and report. Equal donor per cell then cell. Fixed all roots equal. HP zero death. Mean of exactly reversed runs. Compare active resident costs and report startup. No time claim outside 0.90 to 1.10. Flag 20x P per entry.',
         sequence=['B12 vs Plan HP >=.5, L>0 no win decline and time gates','B12 vs KA fixed >=.25 L>0','E12 vs B12','E12 vs Extra12, both E effects positive confidence lower, no win declines, matching time'],
         fixed_contract='all online picks union plus near and presalted alternative. stream 5 uniform 16. First eight by F11 index additional stream 6 uniform 32. Same conditions, one ticket per action. No retuning. Severe harm <= -5 HP.',
         crosses={'NB':'B12 first Plan subsequent','BN':'Plan first B12 subsequent'},stop='All 13 checks then local archive, code-only local commit. Historical DEV only.'))
    def receipt(k):return dict(path=k+'.json',sha256=digest(W/(k+'.json')))
    save(W/'lock.json',dict(**panels,fixed=fixed,head=HEAD,gatebook_sha256=digest(B/'gatebook.json'),**{k:receipt(k)for k in ('start','training','confirmed')}))
    print(timings,guard())
if __name__=='__main__':run()
