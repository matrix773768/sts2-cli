"""Inspect the final card reward of Act I before the Act II map or boss is exposed."""
from menus2 import *
def transition(q,qualify):
 if q['after']and q['public']['act']==1 and q['public']['floor']==16 and qualify(dict(q,after=False))=='candidate':
  return True
 return False
def init():
 global pub,qualify
 import bv,public8 as pub
 from od_models import qualify
def snapshots(chunk):
 i,src=chunk;p=U/f'between/{i:04d}.gz'
 if p.exists():return len(read(p))
 z=[]
 for group,s,path,h in src:
  assert fh(ROOT/path)==h
  a=read(ROOT/path);w=a['world'];Q={x['step']:x for x in a['query']}
  late={x['step']:x for x in a['model_requests']if x.get('reason')=='post_boss'}
  v=[]
  for row in w['rows']:
   t=row['step']
   if t not in late:continue
   q=pub.query(w,row,Q[t]);g=late[t]
   assert q['after']and q['decision']['base']==g['choice']==g['base']and Q[t]['hash']==sig(q)
   if not transition(q,qualify):
    v.append(dict(omit=qualify(dict(q,after=False)),t=t));continue
   cards=[k['projection']['deck'][-1]for k in row['ov']['candidates'][:3]]
   x=compact(q['public'],cards,g['base'],t)
   x.update(lookup=q['boss'],phase=q['public']['phase'],query=sig(q),decksig=sig(q['public']['deck']))
   v.append(x)
  z.append(dict(s=s,grp=group,y=None if a['status']=='ActionLimit'else int(a['status']=='Boss2Clear'),clear1=int(bool(w['act2_milestones']['boss1'])),late=v))
 put(p,z)
 return len(z)
def loadbetween():
 return [x for i in range(184)for x in read(U/f'between/{i:04d}.gz')]
def intermission(n,m=184):
 z=read(U/'boss-src.gz')
 assert len(z)==184*128
 t=time.monotonic()
 with ProcessPoolExecutor(n,initializer=init)as pp:
  for i,v in enumerate(pp.map(snapshots,[(j,z[j*128:j*128+128])for j in range(m)]),1):
   if i%16==0 or i==1 or i==m:update('bridge-card',i,m,t)
def analysis(m=184):
 z=[x for i in range(m)for x in read(U/f'between/{i:04d}.gz')]
 print(len(z),Counter((x['clear1'],len(x['late']))for x in z),Counter(v.get('omit','eligible')for x in z for v in x['late']))
 allrows=[]
 for g in ['mix','L','P']:
  rows=defaultdict(list)
  for u in z:
   if (g!='mix'and u['grp'][0]!=g)or u['y']is None:continue
   for x in u['late']:
    if 'omit'in x:continue
    for j,k in enumerate(x['card']+['skip']):
     rows[k.rstrip('+')].append((x['base']==j,u['y']))
  for k,t in sorted(rows.items(),key=lambda v:-len(v[1])):
   pick=[b for a,b in t if a];nopick=[b for a,b in t if not a]
   allrows.append(dict(g=g,card=k,seen=len(t),chose=len(pick),rate=len(pick)/len(t),wins=sum(pick),passrate=sum(pick)/len(pick)if pick else None,other=sum(nopick)/len(nopick)if nopick else None))
  if g=='mix':print(' '.join(r['card']+':'+str(r['chose'])+'/'+str(r['seen'])for r in allrows if r['seen']>130))
 tab(f'rare-{m}',allrows)
if __name__=='__main__':
 with job():
  if sys.argv[1]=='read':analysis(*map(int,sys.argv[2:]))
  else:intermission(*map(int,sys.argv[1:]))
