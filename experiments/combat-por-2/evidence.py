"""Read-only development evidence and detector controls. Production trajectory is never altered."""
from pobase import *
import gc,labtest,pocold
def test():
 gc.disable()
 parts=[];meters=[];examples={};negative=[]
 for label in ['ltest','fulltest']:
  rows=read(Q/'test'/label/'done.json')
  for pair in rows:
   a,b,c=pair
   assert a['digest']==b['digest']==c['digest'] and a['open']==b['open']==c['open']
   assert a['stats'][5]==c['stats'][5] and a['stats'][15]==0
   meters.append(dict(panel=label,arm=a['arm'],i=a['i'],roots=a['roots'],nodes=a['nodes'],open=a['open'],hash=a['digest'],
      offSteps=a['stats'][5],onSteps=c['stats'][5],offNs=a['stats'][11],onNs=c['stats'][11],memoNs=c['stats'][10],
      savedScalar=c['stats'][8],examined=c['cert'][0],swaps=c['cert'][1],sameMid=c['cert'][2],equalState=c['cert'][3],
      onlyRelaxed=c['cert'][4],strict=c['cert'][5],cached=c['cert'][6],certNs=c['cert'][7],diff=a['stats'][12],
      approxMismatch=a['stats'][13],exact=a['stats'][14],exactMismatch=a['stats'][15]))
   if label!='fulltest':continue
   raw0=read(resolve(a['file'],Q/'test'/label))
   w=raw0['world'];pr=w['por'];arm=a['arm']
   n=Counter()
   def mark(name):
    n[name]+=1
    if name not in examples:examples[name]=[arm,j,raw0['seed']]
   for t,r in zip(w['search_log'],pr['public'],strict=True):
    j=t['step'];assert j==r['step']
    h=r['board'];s=t['stats'];n['roots']+=1
    if h['top']:mark('knownTop')
    if len(h['hand'])>=10:mark('handCap')
    if not h['bag']and not h['top'] and not h['bottom']and h['discard']:mark('emptyDraw')
    if any(p in ('NoDraw','CannotDraw','DrawLock')for p,v in h['powers']):mark('lock')
    if h['choice'] is not None:mark('pendingRoot')
    if s['pending_visits']:mark('pendingBranches')
    if s['known_draws']:mark('knownDraws')
    if not t['count']:mark('empty')
    if 'scores'in t and len(t['scores'])!=len(set(t['scores'])):mark('scoreTies')
    if s['terminal']:mark('settled')
    if len(h['enemies'])>=2:mark('multiple')
    if len(set(e['kind']for e in h['enemies']))<len(h['enemies']):mark('sameNames')
    for v in t['prefixes']:
     if 'event'not in v:continue
     mark(v['event']);mark(v['binding']['kind'])
     mark('deep' if v['prefix']else 'instant')
   parts.append(dict(arm=arm,**n))
   before=labtest.compare(raw0)
   for field in ['quote','search','audit','routes']:
    if not before.get(field):continue
    try:labtest.reject(before,dict(before,**{field:before[field]+['changed']}))
    except AssertionError:negative.append([arm,field])
    else:raise AssertionError(field)
   del raw0,w,pr,before
 table(X/'commute.csv',meters);table(X/'fixtures.csv',parts)
 put(X/'fixture-index.json',dict(examples=examples,rejected=negative))
 for k in ['ltest','fulltest']:
  r=[row for row in meters if row['panel']==k]
  print(k,{name:sum(i[name]for i in r)for name in list(r[0])[3:]if name!='hash'})
 print('controls',len(negative),list(examples))
def learning():
 info=[];curves=[]
 for name in ('p0','main','extended'):
  p=Q/'fit'/name;m=read(p/'train.json');z=read(p/'price.json');n=m.get('n',m.get('trainRoots'))
  hist=list(m['per'].values());assert sum(hist)==n
  info.append(dict(tag=name,n=n,ancestors=m['ancestors'],examples=m['examples'],minimum=min(hist),maximum=max(hist),
       mean=n/len(hist),origins=m['origins'],price=fh(p/'price.json'),scores=z['scores']))
  for seed in z['seeds']:
   record=read(p/f'seed{seed}.json')
   for v in record['curve']:curves.append(dict(roots=n,seed=seed,epoch=v['epoch'],trainLoss=v['deltaHuber'],**v['dev']))
  weights=[read(p/f'seed{i}.json')['curve'][-1]['weights']for i in z['seeds']]
  assert [round(sum(u)/3)for u in zip(*weights)]==z['weights']
  curves.append(dict(roots=n,seed='mean',epoch=10,**z['scores']['L']))
 put(X/'learning.json',info);table(X/'learning.csv',curves)
 put(X/'trigger.json',read(Q/'fixed/a/fixed.json'))
 put(X/'prior.json',dict(faults=read(Q/'prior/b/fault/done.json'),cold=read(Q/'prior/a/cold/done.json'),small=read(Q/'test/it0/small.json')))
if __name__=='__main__':test();learning()
