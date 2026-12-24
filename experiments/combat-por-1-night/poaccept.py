"""Allocate both confirmation panels before any outcome is opened.
The main policy, material changes and analysis plan are declared once.
"""
from pobase import *
import porun,polab
def lock(blocks=8,combat=3):
 assert blocks in (4,8) and combat in (2,3,4)
 verify()
 lock=Q/'freeze'
 assert not lock.exists()
 cfg=read(Q/'plans/factor.json')
 keys=['L','Wide','Line','Focus96']
 candidates={k:cfg['arms'][k] for k in keys}
 assert candidates['Wide']==dict(mode=2,variant=6,identity=True,guard=True,dose=2,pack=True,cap=192,challenge=2)
 assert dict(candidates['Wide'],cap=96)==candidates['Focus96']
 assert candidates['Line']==dict(mode=7,variant=5,guard=True,pack=True)
 assert candidates['L']==dict(mode=0)
 build=cfg['build'];assert build=='p10'
 code=polab.engine(build)
 assert code['sha256']=='47aaa0ddb348e916b507572117d9f90a88dfb3c90048f650dce62a33e1a9fecd'
 # Explicit joint exclusions: no previous exposure even under aliases.
 reg=read(Q/'roster.gz')
 disjoint=set();allworlds=reg['worlds']
 for k,g in allworlds.items():
  for r in g:
   assert not disjoint.intersection([r['seed'],r['low32']])
   disjoint.update((r['seed'],r['low32']))
 assert all(read(p)['role']in ('dev','qual')for p in (Q/'plans').glob('*.json'))
 n=blocks*768;m=combat*512
 d=check(1e9)
 daily=read(Q/'runs/factor/data.gz')
 avg={k:sum(a['artifact']['size']for a in daily if a['arm']==k)/640 for k in keys}
 expected=sum(avg.values())*n+(sum(avg.values())+avg['L'])*m
 provision=expected*1.055+0.6e9
 assert d['free']>=110e9+provision,(d['free'],provision,expected)
 cost=(1665+267)/3840
 seconds=cost*(n*len(keys)+m*(len(keys)+1))*1.11+(blocks*4+combat*2)*10
 assert left()>seconds+2100,(left(),seconds)
 resources=dict(before=d,estimatedGB=expected/1e9,provisionGB=provision/1e9,estimateSeconds=seconds,source='640 dev factorial, pilot x 1.11 + launches',available=left())
 # Balanced first-order sequence. Rotate the second set of four periods.
 design=[[0,1,3,2],[1,2,0,3],[2,3,1,0],[3,0,2,1],[2,0,3,1],[0,1,2,3],[1,3,0,2],[3,2,1,0]]
 for group in [design[:4],design[4:]]:
  assert all(set(x)==set(range(4)) for x in zip(*group))
  assert len({(i,j)for line in group for i,j in zip(line,line[1:])})==12
 items=[]
 def add(tag,role,start,size,models,task,**kw):
  items.append(dict(tag=tag,role=role,start=start,n=size,models=models,build=build,kind=task,workers=9,**kw))
 for j in range(combat):
  base='Donor'+str(j)
  add(base,'confirmCombat',j*512,512,dict(L=candidates['L']),'porun',trace=3)
  add('Battle'+str(j),'confirmCombat',j*512,512,candidates,'poeval',trace=5,origin=base,sample='all',parent='L')
 for j,order in enumerate(design[:blocks]):
  for ix in order:
   arm=keys[ix]
   add('Natural'+str(j)+arm,'confirmWorld',j*768,768,{arm:candidates[arm]},'porun',trace=2)
 scripts={f.name:fh(f)for f in (HERE/(s+'.py')for s in (
    'pobase','pohost','polab','poidentity','poentry','poeval','poextra','popack','poanchor','porun','porows','poaccept','postats'))}
 plan=dict(at=now(),timeLeft=left(),producer=code,policy=scripts,allocation=fh(Q/'roster.gz'),build=build,
    n=n,m=m,model=candidates,armOrder=keys,resource=resources,steps=items,procedure=[
    'Single reveal after both cohorts. No tuning. No substitution of failed original ancestors or arms.',
    'Primary: Wide minus L natural probability of Boss2Clear. All assigned starts, unresolved shown separately, lower/upper treatment bounds. No percentage on survivors as a primary result.',
    'Co-primary battle evidence: Wide minus L native final HP per reached settled fight including zero on death. Same L donor start. Original living/dead prefix restored, no matching post-action RNG.',
    'Win, death, consumables, delay, turns, invalid, cap, rejected samples, throughput, decisions, fallback, Focus96 and Line are supporting contrasts only. No equivalence claim.',
    'Paired percentile intervals, 95%, 9999 cluster resamples with replacement, seed 261224, ratio of sums for combat clusters. Show discordant wins. Two distinct estimands, no pooled success test.',
    'Same initial world within block. Dedicated cold homogeneous natural jobs in balanced order, per-block production plus FULL plus independent reader, stop on resource limit and show unprocessed assignments. Last completed common prefix only for matched wall comparisons.',
    'For each tag cold-replay first two seeds in reverse order, up to last three encounters for battles. Recheck L with official process on the first two starts of each natural block and donor block. Preserve unresolved.',
    'Original identity permitted after infrastructure interruptions only. No public mismatch dismissed. No re-running failed native attempts as successes. No post hoc panel extension.'])
 h=put(lock/'protocol.json',plan)
 for x in items:
  z=x.copy();tag=z.pop('tag');z.pop('kind');models=z.pop('models')
  put(lock/(tag+'.json'),dict(x,protocol=h))
  p=porun.register(tag,models=models,**z,reserve=1650,disk=2e9,protocol=h)
  assert p['seeds']==[v['seed']for v in allworlds[p['role']][p['start']:p['start']+len(p['seeds'])]]
 put(lock/'ready.json',dict(protocol=h,at=now(),plans={x['tag']:fh(Q/'plans'/(x['tag']+'.json'))for x in items}))
 event('locked',protocol=h,blocks=blocks,donorBlocks=combat,resources=resources)
 put(X/'protocol.json',plan)
 progress('frozen',protocol=h)
 print(h,resources)
def verify_plan():
 root=Q/'freeze';a=read(root/'ready.json');p=read(root/'protocol.json')
 assert a['protocol']==fh(root/'protocol.json')==fh(X/'protocol.json')
 assert p['allocation']==fh(Q/'roster.gz')
 assert all(fh(HERE/s)==v for s,v in p['policy'].items())
 assert all(h==fh(Q/'plans'/(k+'.json'))for k,h in a['plans'].items())
 assert polab.engine('p10')==p['producer']
 return p
if __name__=='__main__':
 with writer():
  lock(*map(int,sys.argv[1:]))
  verify_plan()
