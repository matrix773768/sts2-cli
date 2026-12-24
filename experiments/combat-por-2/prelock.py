"""One-time pre-registration gate. No confirm outcome or panel is opened here."""
from pobase import *
import series,statistics,sequential
def wins(tag,key):
 d=read(Q/'plans'/f'{tag}.json');out={}
 for i in d['ids']:
  r=next(z for z in series.get(tag,i) if z['arm']==key)
  if not r['ok']:continue
  z=r['items'];out[i]=(statistics.fmean(l['hp']for l in z),statistics.fmean(l['cpu']for l in z))
 return out
def cpu_match():
 # Compare on the pre-specified 32 pilot ancestors. Nearest CPU total to I-H at 192, no outcome use.
 pairs={}
 for tag,names in [('Cost',['Safe@128','I@128','II@96','II@128','II@160']),('PF',['Safe','I','II'])]:
  for k in names:
   v=[t for i in range(32)for z in series.get(tag,i)if z['arm']==k for t in z['items']if t['ok']]
   pairs[k]=statistics.fmean(t['cpu']for t in v)
 best=min(('II','II@160','II@128','II@96'),key=lambda k:abs(pairs[k]-pairs['I']))
 return dict(target='I',chosen=best,pilot=pairs,tolerance=.03,check='first 64 independent donors, actual average CPU per battle within 3%')
def lock():
 verify()
 with writer():
  assert not (Q/'locked.json').exists()
  assert read(Q/'test/fulltest/done.json')
  assert fh(X/'looks.json')==fh(Q/'looks.json') and read(X/'looks.json')==sequential.RULE
  sequential.selftest()
  t=read(X/'increase.json');n=t['dev']
  assert t['tier']=='M'and fh(X/'increase.json')==fh(Q/'increase.json')
  assert read(Q/'fit/extended/train.json')['trainRoots']==t['trainRoots'] and fh(Q/'fit/extended/price.json')==fh(X/'price-extended.json')
  for st in ('DD','DV'):
   assert read(Q/'runs'/st/'done.json')['ok']==n
   assert read(Q/'plans'/f'{st}.json')['role']=='dev'
  assert read(Q/'review/dev/done.json')['tracks']['DV']['n']==n
  assert (Q/'repeat/dev/verified.json').is_file()
  assert all(read(p)['role'] in ('dev','train') for p in (Q/'plans').glob('*.json'))
  ids=read(X/'roster.gz')['worlds']
  assert fh(X/'roster.gz')==fh(Q/'roster.gz')
  names=['Safe','I','II','IL','IIL']
  vals={k:wins('DV',k)for k in names}
  panel=sorted(set.intersection(*(set(z)for z in vals.values())))
  ranking={}
  for k in ['IL','IIL']:
   ranking[k]=[statistics.fmean(vals[k][i][0]-vals[k[:-1]][i][0]for i in panel),statistics.fmean(vals[k][i][1]for i in panel)]
  nominee=max(ranking,key=lambda k:(ranking[k][0],-ranking[k][1],k=='IIL'))
  natural=names[:3]+[nominee]
  combat='confirmCombat';world='confirmWorld';match=cpu_match()
  def spec(tag,role,size,keys,origin='-',build='l2'):
   return [tag,build,role,0,size,8,keys,origin]
  schedule=[
    spec('AD',combat,t['fight'],'donor',build='p10'),
    spec('AF',combat,t['fight'],','.join(names),'AD'),
    spec('AP',combat,32,','.join(names+['Safe@384']),'AD'),
    spec('AB',combat,64,'W','AD','p10'),
    spec('AN',world,256,','.join(natural)),
    ['AN2','l2',world,256,256,8,','.join(natural),'-'],
    ['AN3','l2',world,512,512,8,','.join(natural),'-'],
    spec('AW',world,128,'W',build='p10')]
  if match['chosen']!='II':
   schedule.insert(4,spec('AC',combat,64,'I,'+match['chosen'],'AD'))
  print('dev',len(panel),ranking,nominee,match)
  for role,count in [(combat,t['fight']),(world,t['world'])]:
   assert len(ids[role])>=count
  data=dict(at=now(),head=HEAD,tier='M validation with L+ training. AN2 and AN3 conditional only.',sequential=sequential.RULE,dose=fh(X/'increase.json'),roster=fh(X/'roster.gz'),
    identity=fh(Q/'identity.json'),stage1=fh(X/'i-lock.json'),model=fh(X/'price-extended.json'),
    script={k.name:fh(k)for k in HERE.glob('*.py')},code={k:bind(Q/'build'/k/'meta.json',Q)for k in ('l2','r1','i1','safe')},
    guarded=bind(Q/'build/guarded/pin.json',Q),build=series.lab.engine('l2'),original=series.lab.engine('p10'),
    dossier={'regression':fh(Q/'fixed/a/fixed.json'),'private':fh(Q/'test/ltest/done.json'),'independent':fh(Q/'review/dev/done.json')},
    arms={k:series.arm(k)for k in names+['W','Official','Safe@384',match['chosen']]},
    schedule=schedule,extras={'AP':['detail','teacher']},decision=dict(development='DV',paired=len(panel),ranking=ranking,nominated=nominee,match=match),
    allocation='register all disjoint canonical and low32 ids. Official/Wide in seeded blocks of two as fixed entry donors. No redrawing under any outcome. All settled fights. AP uses first root of each fight of first 32 donors. AB and AW isolated old-wide bridges. No challenge panel for the unselected L.',
    method='v0.113.0 Ironclad A10 NoSL. P2 beta 1. Wide P10 actor-free, cap 192. All research arms use the same conservative guards. 56 light steps divided per first (min 1), depth 5, stop death, preserve fallback positions. II K=12 + binding requests, up to three deep, no cross-observation queue. Failed rebind goes back to Wide on same budget. POR diagnostic only.',
    keys='Offset entry + local step. Retain actual-intervention and rep18-chance2-online-C plus rep18-chance2-por-open-v1 and rep18-chance2-por-contest-v1, 2 keys each by REP18_CHANCE0. Preserve score and H/F filters. Strict >1, no deep quote.',
    primary={'AF':'ancestral paired means II-H minus I-H terminal HP, death zero and real healing, cost per fight. Also I-H minus Safe, II-H minus Safe and L minus H.',
             'AN':'II-H minus W-safe joint two-act clear. Secondary II-H minus I-H and nominee minus its H. Recovered and lost, first clear, boss reach, visit-conditioned conversion, potions, action limit. Unknown partial identification in addition to paired completed.'},
    stats='Uniform within original ancestor, then across ancestors. Full panels and donor, act, room, target count, W-safe barriers/absence. 10000 percentile resamples of paired ancestors; seeds 20261224 and offsets. Technical unresolved never a win/loss, retain all. Natural ActionLimit is non-clear only with FULL, combat limits unresolved. Other comparisons exploratory.',
    timing='8 processes, slots 0-5 performance cores, balance by cyclic shift with alternating reversals. Fixed counts only. CPU via arena including native proofs, open solve/generation separately; whole panel wall and paired cold audit. Same serialized proof treatment. No operational feedback from confirmation.',
    stop='Pause on AC/memory/disk or identity issue. Quarantine and no reuse as confirmation on leak or false C, raw unresolved retained. Stop after full requested dose and local lightweight commit.')
  h=put(X/'protocol.json',data);assert h==put(Q/'protocol.json',data)
  put(Q/'locked.json',dict(at=now(),sha256=h));event('confirmation lock',sha256=h)
  print(h,now(),schedule)
if __name__=='__main__':lock()
