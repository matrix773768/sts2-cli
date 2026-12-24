"""One immutable policy, one panel, no blind dose selection."""
from tier import *
from spec import config
def run(build):
 assert not (Q/'protocol.json').exists()
 verify()
 import falsify
 negatives=falsify.test()
 a=read(Q/'forecast.json')
 tier=a['selected'];assert tier
 check(tier['peak']);n=tier['roots'];m=tier['fights'];sel=a['result'];keys=sel['keys']
 assert choose(summarize(128))==sel
 assert len(read(Q/'test/a2/result.json'))==5 and len(read(Q/'fixed/a2/fixed.json'))==7
 assert read(Q/'cover/wide/done.json')['n']==128 and read(Q/'cover/small/done.json')['count']==8040
 for tag in ['pilot','fixed','dose','dev']:
  r=read(Q/'review'/tag/'done.json');assert not r['check']['combat']
  assert r['check']['raw']==r['totals']['units']-r['totals']['bad']
 assert fh(X/'roster.gz')==fh(Q/'roster.gz')
 assert not any((Q/'runs'/s).exists()for s in ('roots','fights','Droot','Dfight'))
 code={p.name:fh(p)for p in sorted(HERE.iterdir())if p.suffix in ['.py','.rs']}
 assert all(f in code for f in ('spec.py','work.py','pojob.py','polab.py','review.py','study.py','admission.rs','coverage.py','panel.py'))
 salt=310917
 seq=dict(Droot=['root',['source'],32],roots=['Droot',keys,32],Dfight=['fight',['source'],32],fights=['Dfight',keys,32])
 lock=dict(negative=negatives,head=HEAD,parent=POR2,parentConfig=PARENT,build=build,binary=fh(Q/'build'/build/'por.exe'),identity=fh(X/'identity.json'),
  roster=fh(X/'roster.gz'),budget=a,methods=sel,code=code,arms={k:config(k)for k in keys},n=n,m=m,sequence=seq,workers=8,
  source='P natural uniform on all opened search_log entries by ZIPHASH+seed. L/P alternated by hashed donor pairs, all settled encounters. Blind, no replacing.',
  anchors='POR2 AD and AP only for dev. No reference menus at runtime. A96/48/24/12 use 256/512/1024/2048, k12, depth5. Same price proof. No target restriction.',
  protection='Share greedy and exposed leads. Sparse class 1 zero probes, class 2 max(3,b//3). Class 3 protected Wide. Only for unfinished reference, untried leads or missing boundary and zero random, extend once with no reset through 192.',
  missing='No redraw. Keep native exits and truncation as unresolved. FULL mismatch or leak quarantines. Report paired complete and adversarial +/-1 win, +/-max HP (at least 999 if resource unknown), including entire missing donor.',
  estimand='Death HP zero. All common valid rooms within ancestor -> each donor equal. Stratified paired percentile .025/.975, resample original donors in own stratum, 10000 times. Physical throughput uses elapsed matched blocks with receipt pass, separate cold jobs. Development CPU only to match fixed W.',
  root='One random decision per P donor. Compare only sampled step. P commitment in eligible post-gate menu or legal one-step fallback, distinct chosen; C comparable nonterminal only, pGap <= 0.5. Exact wins, random exposures and misses separated.',
  seed=salt,reps=10000,passRule='nomination, safety, >=30% same-root physical reduction, CPU ratio <=0.85 and upper <1, higher combined throughput incl. reader, HP low >-0.25 and win low >-0.005, robust missing bound. No promotion.',
  clocks='arena CPU (Python plus native) through proofs. C nested, block timers and job meters separate. Wtime only if 0.9<=A/W<=1.1. Case reruns and shadow off critical path.',
  at=now())
 for name in ('sweep','nominations','forecast'):put(X/(name+'.json'),(Q/(name+'.json')).read_bytes())
 h=put(X/'protocol.json',lock);assert h==put(Q/'protocol.json',lock)
 print(now(),n,m,sel,h)
