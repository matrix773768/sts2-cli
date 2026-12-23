"""New development replication. The pool and primary contrast were chosen before these starts."""
from base2 import *
from pilot2 import result,block
import opportunities2 as op,branch2 as br,safety2
from copy2 import options,match
K='replicate';J='rerun'
def admit():
 assert not (X/'confirm.json').exists()and left()>16800
 assert not (U/'race'/K).exists()
 tag(K,dict(at=now(),pool='dev',n=5120,order=sig(ids('dev')[:5120]),topic='StampedeCard then Tremble',files=files('replica2.py repstats2.py RECHECK.md copy2.py opportunities2.py branch2.py safety2.py')))
def assign():
 n=lock(K)['n'];z=[x for i in range(0,n,64)for x in read(U/f'rep-menus/{i//64:04d}.gz')]
 assert [u['s']for u in z]==ids('dev')[:n]
 lookup={(x['s'],r['t']):r['hash']for x in z for r in x['offers']}
 data={x['s']:x for x in z};rows=[]
 for j,(a,b)in enumerate(match(options(z))):
  if a['case']not in ['StampedeCard','Tremble']:continue
  for k,u in enumerate((a,b)):
   assert int(u['n']>0)==k and a['case']==b['case']
   t=u['step'];s=u['s'];pick=u['target']if u['b']==u['other']else u['other']
   q=next(v for v in data[s]['offers']if v['t']==t)
   lp=lambda p:math.log(max(p,1.e-7))-math.log(max(1-p,1.e-7))
   score=lp(q['prob'][u['target']])-lp(q['prob'][u['other']])
   rows.append(dict(exp='dose',seq=j,s=s,step=t,pre=lookup[s,t],pick=pick,info=u,score=score))
 assert len(rows)==len(set(v['s']for v in rows))
 p=U/'rep-schedule.gz';put(p,rows)
 tag(J,dict(at=now(),n=len(rows),data=bind(p),files=files('replicate.json')))
 print('assigned',len(rows),now())
def playone(r):
 import pilot2
 task=['race/'+J,r['s'],'L',[r['step'],r['pick'],r['pre']]]
 return safety2.check(task,pilot2.ww,pilot2.launch,task)
def run(k):
 c=lock(k);t=time.monotonic();form=k==K
 if form:
  data=ids('dev')[:c['n']];assert sig(data)==c['order']
 else:
  data=unbind(c['data']);ori={u[0]:u for u,v in result(K)}
 with ProcessPoolExecutor(10,initializer=op.boot if form else br.boot,initargs=(None,)if form else ())as pp,ProcessPoolExecutor(2,initializer=op.openreader if form else br.check)as rp:
  for i in range(0,len(data),64):
   work=data[i:i+64];p=block(k,i//64);h=guard()
   if p.exists():
    b=read(p);assert b['tasks']==work
    if form:assert fh(U/f'rep-menus/{i//64:04d}.gz')==b['public']
    continue
   assert left()>11800 and not (X/'confirm.json').exists()
   a=[None]*len(work);v=a.copy();s=time.monotonic()
   futures={(pp.submit(op.protected,['race/'+k,u,'L',None])if form else pp.submit(playone,u)):j for j,u in enumerate(work)}
   for f in as_completed(futures):
    j=futures[f];a[j]=f.result();u=work[j]
    v[j]=rp.submit(op.verify,a[j])if form else rp.submit(br.audit,u,a[j],ori[u['s']])
   out=[f.result()for f in v];m=None
   if form:
    m=put(U/f'rep-menus/{i//64:04d}.gz',[x[1]for x in out]);out=[x[0]for x in out]
   put(p,dict(tasks=work,refs=a,reads=out,h=h,public=m,wall=time.monotonic()-s))
   update(k,i+len(work),len(data),t,battles=sum(x['battles']for x in out))
if __name__=='__main__':
 with job():
  if sys.argv[1]=='admit':admit()
  else:
   safety2.recycle(run,K)
   if not (X/(J+'.json')).exists():assign()
   safety2.recycle(run,J)
