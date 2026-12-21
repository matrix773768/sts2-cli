from domain import *
def approve():
 assert read('pilot-resume.json')['identical']==768
 rates=read('pilot.json')[1:]
 slow={k:min(b[k]for b in rates)for k in rates[0]if k.endswith('_s')}
 slow['training_s']=min(float(x['hz']) for x in loadtab('pilot-timing')[-2:])
 n=len(groups())*256
 est=(262144/slow['anonymous_s']+12288/slow['training_s']+2*40*256/slow['native_s']+2*n*7*(2.5/slow['side_s']+1.5/slow['verify_s'])+len(groups())*7/slow['bounded_s']+240)*1.25
 assert not oldpairs().intersection(PRIMARY)
 p=dict(at=now(),tier='L+',parents=fh('parent.json'),proof=fh('support.json'),main=PRIMARY,extensions=EXTRA,synthetic=list(range(64)),roots=list(range(256)),sides=['without','with'],pilot=PILOT,
 inputs={f.name:fh(f)for f in [*X.glob('*.py'),X/'micro4.rs',X/'engines.json',X/'GRM-4.md']},slow=slow,sec_with_25pct=est,peak_host=max(b['peak']for b in rates),peak_cuda=max(int(x['peak'])for x in loadtab('pilot-timing')),guard=guard(gpu=True),
 resources='14GB work + 5GB close + 100 GB untouched. no new quota or continuation. AC, parked, RAM > 2GB, GPU <87 C.',
 protocol='Anonymous single entity streams only, no pair labels. No unseen entity claim. Old contacts via support.json. Actor family holds both forms and backgrounds together. Same bit pattern includes morphs and mirrors. J is new whole chain with known components, P parallel, excluded from primary.',
 pool=[87027,262144],dev=[87029,16384],updates=12288,seeds=SEEDS,selection='final deterministic per seed, batch 256, cadence 256, last 512 resume. 0.98 x2 same level, -0.01 backoff, 25% minimum base.',
 pairing='common environment index i, independently generated states (native 491100+i, synthetic 671103+i); action chosen; all entities including dormant distractors. Exact inputs and public grammar see pinned domain.py. Both sides before scoring.',
 truth='projected BEGIN, HIT, WARD, GAIN, SHOT, BURN, END or PULSE, ECHO. order, qty, source, target, parent, inferred premodifier, per-event energy, both hp & shield, burn/charge masks; final draw/discard counts, death, response and net. Exact ordering, no internal positions. Ambiguous truth [0,1], failed decode 0. No replacement.',
 scoring='Macro seed, root, pair, family. Whole-group 5000 bootstrap by family with PCG64(472), shared environment i across arms PCG64(473), and collapsed actor-program sensitivity. Very small panels descriptive. Effective depth by observed responses. First disagreement and rescue by replacing only act, only response or termination (deterministic).',
 prob='Uniform empirical distribution over seven frozen joint deterministic policies tied across sides. Brier and expected threshold vs posterior >=.5. failed paths left unresolved with bounds. Optional full categorical frontier at i=37 each group/seed cap8 eps1e-12. End thresholds and upward flips 4,6,7,8(primary),9,10,12. Report FP/FN by form and source.',
 controls='Primary route filters by public type/owner/phase. Matched all IDs. i in [0,7,19,37,66,127,193,255] per group/seed for invariances, ownership, timing, charge/cut and order replay. Old Z common support S Inflame Conflagration, D Prowess Untouchable, F FeelNoPainCard TheHunt, A CharonsAshes Assassinate only for counterfactual comparisons. Old queries frozen.',
 scope='No formal action selection, no full battle, no training on combined outcomes. Close after independent reconstruction, checksum and light local commit.')
 print(put('plan.json',p),est)
if __name__=='__main__':
 with job('lock'):approve()
