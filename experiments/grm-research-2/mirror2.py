"""Post-score integrity audit only. Rebuild the two rankings from original native option records.
No use of legacy2.canonical, legacy2.score or either policy implementation. No new game or intervention."""
from base2 import *
def init():
 global le,net,coef,qof,valid
 import bv,od_live,torch,public8,od_models
 ref=read(R/'configs/rep-battle-official.json')['outside']['card_rewards']
 assert ref['step']==32000 and fh(A/ref['path'])==ref['sha256']
 n=od_live.nv.p.native;torch.set_num_threads(1)
 le=n.learning;net=n.model_from(A/ref['path'],'cpu').eval()
 assert (lock('confirm')['early'],lock('confirm')['late'])==('card','off')
 coef=lock('card')['coefficients'];qof=public8.query;valid=od_models.qualify
def grade(row,prob):
 # Compare raw B-XL against skip. Transcribe the locked constants explicitly.
 act=row['ov_pre']['act'];base=row['ov']['base']
 alpha,take,margin,first,last={1:(.83,.012,4000000,.22,.63),2:(.72,.028,4500000,0.,1.)}[act]
 odds=[math.log(max(1.e-7,float(y))/max(1.e-7,1.-float(y)))for y in prob]
 scores=[-10**26]*3+[0]
 for j in range(3):
  card=row['ov']['candidates'][j]['projection']['deck'][-1]
  h=coef.get(card['kind'])
  if h is None:
   if j==base:return base
   continue
  result=alpha*(odds[j]-odds[3])+take
  for k,c in [('mix1',first),('total',last)]:
   if c:result+=c*(h[k]['main']+(h[k]['up']if card['level'] else 0))
  scores[j]=round(result*10**8)
 top=max(range(4),key=scores.__getitem__)
 return top if scores[top]>scores[base]+margin else base
def structural(w,row):
 p=row['ov_pre']
 assert len(row['opts'])==4
 for j,(v,u)in enumerate(zip(row['ov']['candidates'],row['opts'],strict=True)):
  assert j==v['id']
  raw={**p,**v['projection']}
  assert w['maps'][u['map']]==w['maps'][row['pre']['map']]
  assert [w['cards'][ix]for ix in u['deck']]==raw['deck']
  assert u['phase']=='AfterCardChoice'
  for k,y in u.items():
   if k not in ('phase','deck','map'):
    assert raw[{'cap':'belt','slots':'potion_slots'}.get(k,k)]==y,k
def scores(w,vs):
 f=le.Family(w['cards'],w['maps'])
 q=[(f,f.state(y))for x in vs for y in x['opts']]
 f.finish()
 return le.probability(net,q,'cpu').reshape(-1,4)
def read_path(item,alias,counts):
 seed,arm,fn,h,*_=item
 if fn.startswith('technical/'):
  counts['technical']+=1
  return []
 assert arm in ('L','R')and fh(U/fn)==h
 a=read(U/fn);w=a['world'];assert a['seed']==seed and a['arm']==arm
 req={r['step']:r for r in a['model_requests']if r['kind']=='card'}
 qs={r['step']:r for r in a['query']};eligible=[];transition=[];counts['paths']+=1
 for row in w['rows']:
  if row['ov']['kind']!='card':continue
  t=row['step'];q=qof(w,row,qs[t]);b=row['ov']['base']
  assert sig(q)==qs[t]['hash'] and w['tape'][t]==row['action']
  if valid(q)!='candidate':
   assert b==row['action']
   if q['after']and (q['public']['act'],q['public']['floor'])==(1,16)and valid(dict(q,after=False))=='candidate':
    # Transition menus are visited by the shadow, but the frozen candidate always retains base.
    counts['unchanged_transition']+=1
    if arm=='L':transition.append([t,b,b])
   counts['fallback']+=1;continue
  assert req[t]['reason']=='candidate' and req[t]['base']==b
  structural(w,row);eligible.append(row)
 if not eligible:return transition
 checks=[];diverged=False
 for row,prob in zip(eligible,scores(w,eligible),strict=True):
  t=row['step'];b=row['ov']['base'];act=row['action'];base=int(prob.argmax())
  counts['menus']+=1
  if base!=b:
   counts['base_batch']+=1
   prob=scores(w,[row])[0]
   assert int(prob.argmax())==b,(seed,t,prob,b)
  if arm=='L':
   assert act==b
   if diverged:continue
  step=grade(row,prob)
  if arm=='R'and step!=act:
   counts['rerank_batch']+=1;step=grade(row,scores(w,[row])[0])
  if arm=='R':
   assert step==act,(seed,t,act,step,prob)
   counts['R_menus']+=1;counts['changes']+=int(act!=b)
  else:
   checks.append([t,step,b]);diverged=step!=b
   counts['L_prefix']+=1
   if alias:assert not diverged
 return sorted(checks+[v for v in transition if not diverged or v[0]<checks[-1][0]])
def chunk(j):
 guard();p=U/f'accepted/confirm/{j:04d}.gz';r=read(p);counts=Counter()
 assert fh(p)==read(U/f'receipt/confirm/{j:04d}.gz')['input']
 for a,b,shadow in zip(r['refs'][::2],r['refs'][1::2],r['shadow'],strict=True):
  shared=a[2]==b[2]
  checks=read_path(a,shared,counts)
  assert checks==shadow,(a[0],checks[-1:],shadow[-1:])
  if not shared:read_path(b,False,counts)
 return dict(batch=j,source=fh(p),**counts)
def run(n=7):
 t=time.perf_counter();total=Counter();rows=[]
 cfg=lock('confirm');blocks=math.ceil(cfg['n']/cfg['batch'])
 with ProcessPoolExecutor(n,initializer=init)as ex:
  for i,row in enumerate(ex.map(chunk,range(blocks)),1):
   rows.append(row);total.update({k:v for k,v in row.items()if k not in ('batch','source')})
   if i%8==0 or i in (1,blocks):update('mirror',i,blocks,t)
 assert total['changes']==read(X/'exposure.json')['modifications']
 assert total['paths']==read(X/'audit-confirm.json')['cost']['reader_files']and total['technical']==6
 tab('mirror',rows)
 put(X/'audit-mirror.json',dict(at=now(),program=fh(HERE/'mirror2.py'),review=fh(X/'audit-confirm.json'),seconds=time.perf_counter()-t,counts=total))
 print(total)
if __name__=='__main__':
 with job():
  if sys.argv[1:] == ['sample']:init();print(chunk(0))
  else:run()
