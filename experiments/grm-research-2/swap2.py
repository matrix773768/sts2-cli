"""Prospective one-off donor swap on matched historical pairs. Not a deployment policy."""
from base2 import *
from pilot2 import result,block
from menus2 import sources
def setup():
 bank={r['seed']:r for r in sources()};trials=[];seen=set()
 for i,item in enumerate(read(U/'donors.gz')):
  if not item['diff']:continue
  x,y=item['items']
  assert sorted(x['cards'])==sorted(y['cards'])and x['chosen']==y['other']and y['chosen']==x['other']and y['chosen']!=x['chosen']
  for a in (x,y):
   s=a['seed'];assert s not in seen;seen.add(s)
   trials.append(dict(pair=i,act=item['act'],ref=bank[s],step=a['step'],home=a['chosen'],away=a['other'],flip=int(a['swap']==a['other']),cards=a['cards']))
 p=U/'exchange.gz';put(p,trials)
 tag('exchange',dict(at=now(),donors=fh(U/'donors.gz'),refs=bind(p),pairs=len(trials)//2,files=files('swap2.py matched2.py'),direction='Legacy at home minus donor choice in same world, then Legacy. Complete pairs; bound all. Cluster at menu pair. Secondary split by direction and act. Development inference only.'))
 print(len(trials))
def start():
 import pilot2
 pilot2.boot(None)
def run(r):
 import pilot2
 s=r['ref']['seed'];f=r['ref'];p=V/f['path'];assert fh(p)==f['source']
 a=read(p);t=r['step']
 z=next(v for v in a['query']if v['step']==t)
 j=(r['cards']+['~']).index(r['away'])
 b=pilot2.launch(['race/exchange',s,'L',[t,j,z['hash']]])
 return [[s,'L',f['path'],f['source'],f['size'],0.,0,0],b]
def startread():
 import pilot2
 pilot2.replay(None)
def inspect(r,refs):
 import pilot2
 from menus2 import cn
 data=[]
 for k,(root,ref)in enumerate(zip([V,U],refs)):
  pilot2.rw.U=root;data.append(pilot2.independent(ref))
  a=read(root/ref[2]);w=a['world'];t=r['step'];row=next(x for x in w['rows']if x['step']==t)
  cards=[cn(op['projection']['deck'][-1])for op in row['ov']['candidates'][:3]]
  assert cards==r['cards']and (cards+['~'])[row['action']]==r['away' if k else 'home']
  assert bool(a['forced'])==bool(k) and not a['model']
  if k:assert start==w['tape'][:t]and pre==row['ov_pre']and opts==row['ov']
  else:start=w['tape'][:t];pre=row['ov_pre'];opts=row['ov']
 return data
def play():
 cfg=lock('exchange');vals=unbind(cfg['refs']);t=time.monotonic()
 with ProcessPoolExecutor(10,initializer=start)as pr,ProcessPoolExecutor(2,initializer=startread)as ar:
  for i in range(0,len(vals),48):
   z=vals[i:i+48];p=block('exchange',i//48);h=guard()
   if p.exists():assert read(p)['tasks']==z;continue
   v=[None]*len(z);a=v.copy();s=time.monotonic();jobs={pr.submit(run,r):j for j,r in enumerate(z)}
   for job0 in as_completed(jobs):
    ix=jobs[job0];v[ix]=job0.result();a[ix]=ar.submit(inspect,z[ix],v[ix])
   vs=[x for pair in v for x in pair];rs=[x for task in a for x in task.result()]
   put(p,dict(tasks=z,refs=vs,reads=rs,h=h,seconds=time.monotonic()-s));update('exchange',i+len(z),len(vals),t,battles=sum(z['battles']for z in rs[1::2]))
def analysis():
 cfg=lock('exchange');vals=unbind(cfg['refs']);vs=[v for _,v in result('exchange')];assert len(vs)==len(vals)*2
 rows=[]
 for z,a,b in zip(vals,vs[::2],vs[1::2],strict=True):
  assert z['ref']['seed']==a['seed']==b['seed']
  rows.append(dict(pair=z['pair'],seed=a['seed'],step=z['step'],act=z['act'],flip=z['flip'],menu='|'.join(z['cards']),own=z['home'],donor=z['away'],home=a['metrics']['clear2'],away=b['metrics']['clear2'],statusA=a['status'],statusB=b['status'],hashA=a['hash'],hashB=b['hash']))
 tab('worlds-exchange',rows)
 groups=defaultdict(list)
 for a,b in zip(rows[::2],rows[1::2],strict=True):
  assert a['pair']==b['pair']
  for key in ['all','act'+str(a['act']),'flips'+str(a['flip']+b['flip'])]:groups[key].append((a,b))
 ans={}
 for k,g in groups.items():
  c=[z for z in g if all('?'not in (r['home'],r['away'])for r in z)]
  x=np.array([[u['home']-u['away']for u in z]for z in c]);d=x.sum(1)
  y=rng('exch',k).multinomial(len(c),np.bincount(d+2,minlength=5)/len(c),30000)@np.arange(-2,3)/(2*len(c))
  ans[k]=dict(total=len(g),known=len(c),net=d.sum(),saved=(x>0).sum(),lost=(x<0).sum(),delta=x.mean(),interval=np.quantile(y,[.025,.975]),signs=np.bincount(d+2,minlength=5))
 put(X/'exchange-summary.json',ans);print(ans)
if __name__=='__main__':
 with job():
  if not (X/'exchange.json').exists():setup()
  if sys.argv[1]=='play':play();analysis()
