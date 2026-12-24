"""One prospective lock, no natural confirmation. Thresholds are decimal bytes."""
from pobase import *
import deepdev as d,deepwork as work,polab,statistics,platform
def panel(tag):
 p=Q/'dev'/tag;h=read(p/'done.json');a=[read(p/'index'/f'{i}.gz')for i in range(h['total'])]
 return a,h
def avg(a):return statistics.fmean(a)
def run():
 assert not (Q/'runs').exists()and not(X/'protocol.json').exists()
 start=safe()
 assert not list(Q.glob('**/*.partial'))
 proofs=Q/'fixtures/regress3'
 f=read(proofs/'done.json')
 assert f['masked']==32 and f['probes']==6 and all(len(set(t))==1 for t in f['parity'])
 assert read(Q/'fixed/base/cold.json')==read(Q/'fixed/d1/cold.json')
 assert read(Q/'fixed/base/fixed.json')==read(Q/'fixed/d1/fixed.json')
 for label in ['obs2','act1','key1','verify1']:assert len(read(Q/'tests'/label/'done.json'))==5
 for t in read(proofs/'observations.json'):
  for cell in t['cells']:
   if cell.get('pinned'):
    k,hand=cell['pinned'];assert hand[0]==k
 names=['n0','cal','equal','wide1','pool','plus','old3','old3n','transactions','preview','depth3','f0']
 dev={};cost={}
 for name in names:
  a,h=panel(name);dev[name]=bind(Q/'dev'/name/'done.json',Q)
  if name in ('cal','equal','wide1','f0','n0'):
   cost[name]={k:{field:avg(t['arms'][k][field]for t in a)for field in ('cpu','policy','wall','charged','depth','changed','bind')}for k in a[0]['arms']}
 dev['regress3']=bind(proofs/'done.json',Q)
 assert .9<=cost['equal']['Carry']['policy']/cost['equal']['W2816']['policy']<=1.10
 assert .9<=cost['cal']['Top']['policy']/cost['cal']['Fresh']['policy']<=1.1
 assert read(P3D/'protocol.json')['arms']['P']==d.cfg('P3')
 b,bt=panel('pool');c,ct=panel('depth3')
 assert len(b)==32 and len(c)==8 and not any(t['stop']for t in b+c)
 ratio=sum(y['cost']for y in c)/sum(x['cost']for x in b[:len(c)])
 assert ratio<=5 and all(v['pub']==w['pub']for v,w in zip(b,c))
 x=panel('preview')[0]
 v=[u for y in x for u in y['arms'].values()];assert all(t['status']=='ok'for t in v)
 rates=dict(search=avg(t['cost']for t in b),searchAudit=avg(t['check']['wall']for t in b),
    measuredBranches=sum(t['calls'].get('launched',0)for t in b),verification=sum(t['check']['requests']for t in b),
    conditionalCPU=avg(t['meta']['cpu']for t in v),distinctPaths=len(v)/(3*len(x)),rawPerConditional=avg(t['artifact']['size']for t in v),
    fight=sum(cost['cal'][k]['cpu']for k in ['P','Fresh','Top','Carry'])+cost['equal']['W2816']['cpu'],
    donor=cost['n0']['P']['cpu'],workers=8,avgParentBytes=avg(t['arms']['P']['artifact']['size']for t in panel('n0')[0]))
 tiers={}
 for label,N,K,F in [('S',128,4,128),('M',384,8,384),('L',1024,8,768),('L+',2048,16,1536)]:
  nvalue=math.ceil(K*N*max(1.65,rates['distinctPaths']))
  size=(N+F)*max(370000,rates['avgParentBytes']*1.55)+N*160000+F*500000+nvalue*max(70000,rates['rawPerConditional']*2.5)
  reserve=math.ceil(size*1.7+4.2e9)
  cpu=((N+F)*rates['donor']+N*(rates['search']+rates['searchAudit']+.6)+F*(rates['fight']+1)+nvalue*rates['conditionalCPU'])/3600
  tiers[label]=dict(N=N,K=K,F=F,evalMaxNominal=K*N*len(work.ROOT_ARMS),expectedWithMargins=nvalue,rawBytes=int(size),
     incrementalPeak=reserve,hostFree=start['free'],eligible=healthy(start,reserve),cpuHours=cpu,wallHours=[cpu/9,cpu/4.5+1.2])
 z=tiers['L+'];assert z['eligible']
 # Reserve for building, hot jobs, work files, verification and double inventory. No second full archive.
 arms={k:d.cfg('W2816'if k=='Width'else k)for k in work.ARMS}
 allocation=read(Q/'allocation.json');assert allocation['count']==5632 and allocation['digest']==fh(X/'roster.gz')
 for role,l in work.ids().items():
  assert role in ['root','fight','natural']and len(l)==allocation['roles'][role]
 health0=safe(z['incrementalPeak']);q=read(Q/'identity.json')
 phase=['supplyroot','supplyfight','root','fight','value','risk']
 debit=[0,.35e9,.67e9,.92e9,1.31e9,2.0e9]
 doc=dict(head=HEAD,at=now(),stage='DEEP1 v1.1',started=START,host=health0,identity=fh(X/'identity.json'),zip=ZIPHASH,
    binary=fh(Q/'build/d1/por.exe'),build=polab.engine('d1'),proof=read(TARGET/'build/key2/meta.json')['binary'],
    game=q['formal']['version'],policy=q['formal']['id'],runtime=platform.python_version(),caps=['W-safe@192','D1 Width@2816'],
    scripts={f.name:fh(f)for f in sorted(HERE.glob('*.py'))},development=dev,roster=allocation['digest'],allocation=allocation,
    prior=fh(P3D/'deep-exclude.gz'),excluded=57222,gates='occupied.bits + XL + archives + seed/low32 cross + master + historical incidents',
    coverage='P full reached settled openings including forced; exact uniform integer ticket among all search roots in settled fights. L only odd fight donors. Uniform one reached fight by same rule independent of outcomes. All policies on one true entrance. No replacement.',
    tiers=tiers,chosen='L+',N=dict(root=z['N'],fight=z['F']),K_eval=z['K'],newStarts=0,
    natural=False,naturalReason='Owner defers all natural confirmation pending battle savings. Old development timing only. No Carry world is generated on reserved seeds.',
    d3=dict(enabled=True,n=8,ratio=ratio,role='only historical AD 0..7 development, identical D2 prefixes, no confirmation'),pilot=cost,rates=rates,
    resource='70 GB decimal floor, 70.25 GB dispatch plus future allowance; 70.04 emergency; AC and 3.9 GB available RAM. At most 8 active writers plus readers; resumable per ancestor.',
    reserve={name:int(z['incrementalPeak']-v)for name,v in zip(phase,debit)},workers=8,sequence=phase,
    rationale='P and L paired full entrance supply expensive. One ticket per fight ancestor. No new worlds compared from start. Freeze before outcomes.',
    arms=arms,rootArms=work.ROOT_ARMS,budget=dict(K0=2,K=8,J=32,B=192,practical=dict(M=4,K0=1,K=2,limit=2),width=2816),
    pricing='B/C/D two original internal keys, original domains, contest and free retained, strict advantage >1. C scores frozen. Same first C for exact options. Outer conditional first C replaces available reveal quotes in D1*, D2 only reads next completed boundary. Final H/F RL with same hidden head. Parent ties, then D1, protected wins on exact value ties.',
    protection='Queued parent options by full commitment, terminal proof from exact parent only; no invented alternative from a nonempty prefix. Public exact pins and menus. Keep admitted free/B/C/D instantaneous actions only. Baseline and certificates protected, quote failures excluded. Truncation or public mismatch reverts whole batch to P. Never count another combatant as full victory.',
    selection='Sync all. Race K0 then max(protected,2,ceil(M/5)) finalists, paired mean delta; Top floor(Q/K). Small Sync 2. Also Race4/Top4 on same shortlist at K=2 for decomposition. m1/2/4/8/16 with protections. Proof lock if no strict gain. No speculative value for unfinished batch.',
    online='First two eligible reference menus of a battle, at least two comparable paths, no pending choice and no D quotation. Otherwise intact P. M4 plus mandatory overflow; protect parent/wins, top prior, first-action diversity, deterministic public check. Fresh redoes; Carry includes prior plan only after full matching public history, instance observation and exact path rediscovery, no inherited score.',
    keys='Public root identity for outer-K; separate inner-P id outside uint32 held constant across h; original real P quotes. Evaluation on independent tx key after freeze, no cross-arm cache except exact same prefix+path+subsequent P. Separate waiver and resampling domains.',
    errors='Unsettled action cap distinct from technical exceptions. No redraw. No statistical use of invalid rows. Pair-complete within donor; report unidentified HP when missing, binary bounds over all assigned, even unchanged. Stop on invariant failure.',
    risk='Any deliberate sacrifice of on-time cert by a paid choice on live panel: absolute deadlines, all choices saved, 16 common independent conditions per abandonment, P after first commitment; first per battle primary. No Monte Carlo proofs.',
    analysis=dict(primary=['Sync-D1','Carry-Width'],endpoint='victory HP, death=0',full='all reached chosen fights and all valid uniform roots including singletons',cluster='earliest ancestor; within-donor paired mean over independent conditions; preserve assigned donor weights',draws=10000,seed=241224313,levels=[.975,.95],secondary='descriptive 95%, no selection',cost=[.90,1.10],hpUnknown='no bound asserted'))
 put(X/'forecast.json',dict(rates=rates,tiers=tiers,devCPU=cost))
 h=put(X/'protocol.json',doc);assert put(Q/'protocol.json',doc)==h
 print(now(),h,z,ratio)
