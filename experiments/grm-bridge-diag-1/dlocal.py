"""Matched, independent action probe and observable action transcript reader."""
from db import *
from dphysical import specs,root
import brpanel,re
def helper():
 from multiprocessing.util import Finalize
 x=lock('helper');p=U/x['binary']['path'];assert fh(p)==x['binary']['hash']
 z=read(R/'configs/rep-battle-official.json')['outside']
 for k in ('outside','outside_metadata'):assert fh(A/z[k]['path'])==z[k]['sha256']
 pr=subprocess.Popen([p,'stream',R/'experiments',(A/z['outside']['path']).parent],cwd=R,stdout=subprocess.PIPE,stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
 def close():
  pr.stdin.close();pr.stdout.close();pr.wait(timeout=30)
 Finalize(None,close,exitpriority=18)
 def call(j):
  pr.stdin.write(raw(j)+b'\n');pr.stdin.flush()
  line=pr.stdout.readline();assert line,'legacy helper stopped'
  return orjson.loads(line)
 return call

def playable(x,i):
 m=re.search(r'PlayCard \{ hand_idx: (\d+),',x['legal'][i])
 if not m or not x['board'] or x['mask']==i:return
 return int(m.group(1))
def strength(call,o,i,scope):
 t=o['groups'][0]['targets'][0]
 assert t['hp']=='actual'
 base=next(a['base'] for a in o['groups'][0]['styles']if a['name']=='3')
 q=brpanel.request(base,dict(t,key=pair('strength',i+(0 if scope=='pilot'else 8))))
 def fetch(plus,path):return call(dict(combat=q,plus=plus,actions=path))
 def neutral(r):
  b=r['board'];p=dict(b['powers']);st=p.pop('Strength',0)
  return dict(r,board=dict(b,powers=p)),st
 a=fetch(False,[])[0];y=fetch(True,[])
 log0=dict(index=i,scope=scope,request=q,base=a,plus=y,actions=[])
 seen=set()
 for j,act in enumerate(a['legal']):
  idx=playable(a,j)
  if idx is None or idx in seen or a['board']['hand'][idx]['card_type']!='Attack':continue
  seen.add(idx)
  r=dict(index=i,scope=scope,hand=idx,choice=j,action=act,card=a['board']['hand'][idx]['kind'],reason='',delta=None)
  log0['actions'].append(r)
  if isinstance(y,dict):r.update(reason='intervention unavailable');continue
  c,x=neutral(a);d,z=neutral(y[0])
  if c!=d or z!=x+1:r.update(reason='unmatched');continue
  aa=fetch(False,[j]);bb=fetch(True,[j])
  if any(isinstance(w,dict)for w in [aa,bb]):r.update(reason='step');continue
  assert aa[0]==a and bb[0]==y[0]
  before=a['board']['enemies'];after=[u[1]['board']for u in [aa,bb]]
  r.update(frames=[aa[1],bb[1]])
  if not all(b and b['turn']==a['board']['turn']and [e['kind']for e in b['enemies']]==[e['kind']for e in before]for b in after):r['reason']='slot/terminal';continue
  def hp(es):return sum(max(0,e['hp'])for e in es)
  left,right=[hp(before)-hp(b['enemies'])for b in after]
  r.update(control=left,treatment=right,delta=right-left)
 return log0
def local(scope):
 call=helper();rows=[];summary=[]
 if scope!='pilot':lock('predictions')
 for i in range(8 if scope=='pilot'else 64):
  plan=read(root('pilot'if scope=='pilot'else 'menu',i,'tasks'))
  if not plan['groups']:continue
  z=strength(call,plan,i,scope)
  put(U/f'local/{scope}/{i:04d}.gz',z)
  vals=[a['delta']for a in z['actions']if a['delta']is not None]
  rows.extend([{k:b for k,b in a.items()if k!='frames'}for a in z['actions']])
  summary.append(dict(index=i,eligible=len(z['actions']),valid=len(vals),mean=np.mean(vals)if vals else None))
 tab('strength-'+scope,rows);tab('strength-support-'+scope,summary)
 print(scope,len(rows),Counter(z['reason']for z in rows),Counter(r['delta']for r in rows))
def evidence(call,o,w):
 q=next(q for g,j,q,s,n in specs(o) if j==0 and '3'in n)
 r=next(r for r in w['rows']if r['k']==0 and '3'in r['n'])
 assert sig(q)==r['req'] and r['proof']=='FULL'
 tape=r['tape'][:240];z=call(dict(combat=q,actions=tape))
 if isinstance(z,dict):return dict(failure=z['failure'])
 assert sig(z[0]['board'])==r['board']and len(z)==len(tape)+1
 opening=z[0]['board']['hand'];events=[];first=None
 for step,(idx,f)in enumerate(zip(tape,z)):
  k=playable(f,idx)
  if k is not None:
   card=f['board']['hand'][k];turn=f['board']['turn']
   events.append([step,turn,k,card['kind'],card['card_type'],card['block'],card['damage']])
   if card['card_type']=='Power'and first is None:first=turn
 return dict(key=q['key'],req=r['req'],enemy=q['enc'],actions=events,first=first,censored=first is None,complete=len(tape)==len(r['tape']),openingPower=int(any(c['card_type']=='Power'for c in opening)),openingBlock=int(any(c['block']>0 for c in opening)),openingDamage=int(any(c['damage']>0 for c in opening)),openingSize=len(opening),started=int(first is not None),playedBlock=int(any(x[1]==1 and x[-2]>0 for x in events)),board=r['board'],trace=sig(z))
def observe(role):
 call=helper();sel=[]
 if role=='fit':
  for old0 in [0,1]:sel.extend((int(r['slot']),'history'if old0 else 'new')for r in [r for r in readtab('parents')if r['section']=='fit'and int(r['legacy'])==old0][:128])
 else:
  lock('predictions');sel=[(i,'independent')for i in range(352)]
 rows=[];t=time.monotonic()
 for j,(i,region)in enumerate(sel):
  home=P if role=='fit' else U
  o=read(home/f'tasks/{role}/{i:05d}.gz')
  if not o['groups']:continue
  a=evidence(call,o,read(home/f'fights/{role}/{i:05d}.gz'))
  rows.append(dict(slot=i,cohort=region,seed=o['summary']['source']['seed'],**a))
  if j%64==0:update('observed-'+role,j+1,len(sel),t)
 put(U/f'events/{role}.gz',rows);print(role,len(rows),Counter(r.get('failure')for r in rows))
if __name__=='__main__':
 with job():
  if sys.argv[1]=='observe':observe(sys.argv[2])
  else:local(sys.argv[1])
