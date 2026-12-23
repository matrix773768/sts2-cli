"""Independent recount directly from compressed native trajectories. No policy or primary statistics imports."""
from base2 import *
def inspect_path(r):
 s,k,f,h,n,sec,cpu,extra=r;old=f.startswith('training/')
 p=(V if old else U)/f
 blob=p.read_bytes()
 assert len(blob)==n and hashlib.sha256(blob).hexdigest()==h
 if f.startswith('technical/'):
  v=orjson.loads(blob);file=p.with_suffix('.log')
  assert fh(file)==v['sha']and v['task'][1:3]==[s,k]and v['site']in('collect.rs:990:21','collect.rs:990:50')and v['site'].encode()in file.read_bytes()and b'panicked at'in file.read_bytes()
  assert not (U/v['task'][0]/(str(s)+'-'+k+'.gz')).exists()
  return dict(reach1='?',reach2='?',clear1='?',clear2='?'),Counter(failed=1),dict(seed=s,arm=k,status='NativeFailure',signature=None,model=None,forced=None),[]
 a=orjson.loads(gzip.decompress(blob));w=a['world'];pr=a['proof']
 assert a['verified']and a['verification']=='FULL'and w['world']==s==a['seed']
 assert pr['actual']and pr['outside']and pr['boundary']['death']==(a['status']=='Death')
 cnt=pr['counts']
 for q in 'bc':assert cnt.get(q+'_submitted',0)==cnt.get(q+'_passed',0)
 assert len(w['tape'])==w['steps']
 if a['status']=='ActionLimit':assert w['steps']==2500
 else:assert w['status']==a['status']or a['status']=='Boss2Clear'
 finals=[v['win']for v in w['settled']if v['room']=='Boss']
 reached=len(w['od_entries']);assert 0<=len(finals)<=reached<=2
 assert (finals==[True,True])==(a['status']=='Boss2Clear')
 vals={}
 for i in (1,2):
  seen=a['status']!='ActionLimit'or w['ov_end']['act']>i
  vals['reach'+str(i)]=1 if reached>=i else 0 if seen else '?'
  vals['clear'+str(i)]=1 if len(finals)>=i and finals[i-1]else 0 if seen else '?'
 z=Counter(reader_files=1,full_fights=0 if old else len(w['settled']),history=old,bytes=0 if old else n,cpu_ns=cpu,decision_ns=extra)
 if not old:
  assert a['cpu']==cpu and a['od_ns']==extra
  z.update({q+'inner':cnt.get(q+'_passed',0)for q in 'bc'})
 edits=[]
 for x in w['rows']:
  t=x['step'];act=w['tape'][t]
  assert x['action']==act and act!=x['mask']
  if x['ov']['kind']=='card'and x['ov']['base']!=act:
   choice,=[u for u in x['ov']['candidates']if u['id']==act]
   assert all(x['ov_post'][c]==v for c,v in choice['projection'].items())
   edits.append(t)
 return vals,z,a,edits
def chunk(path):
 u=read(path);refs=u['refs'];vs=u['reads']
 assert len(refs)==len(vs)and len(vs)%2==0
 out=[];costs=Counter()
 for i in range(0,len(vs),2):
  (l,c,a,ea),(r,d,b,eb)=map(inspect_path,refs[i:i+2]);assert not ea and a['seed']==b['seed']
  for j,(x,v,e)in enumerate([(l,a,ea),(r,b,eb)]):
   stat=vs[i+j];assert x==stat['metrics']and stat['status']==v['status']and stat['signature']==v['signature']
   assert stat['hash']==refs[i+j][3] and stat['path']==refs[i+j][2]
   assert (stat.get('alias',False)==(v['arm']!=stat['arm']))
   assert not stat.get('alias')or j==1 and refs[i][2]==refs[i+1][2]
   if 'changed'in stat:assert stat['changed']==e
   costs['reader_ns']+=stat['reader_cpu']
  assert a['arm']=='L'and not a['forced']and not a['model']
  invalid='NativeFailure'in (a['status'],b['status'])
  w=a.get('world');v=b.get('world')
  if invalid:pass
  elif eb:
   t=eb[0];assert w['tape'][:t]==v['tape'][:t] and w['tape'][t]!=v['tape'][t]
   g,h=(next(q for q in u['rows']if q['step']==t)for u in (w,v))
   assert all(g[k]==h[k]for k in ('ov_pre','ov','mask','menu','offers'))
  else:assert a['signature']==b['signature'] and w['tape']==v['tape']
  costs.update(c)
  if refs[i][2]==refs[i+1][2] and not c['history']:
   assert vs[i+1]['alias']and vs[i+1]['reader_cpu']==0
   costs['shared']+=1
  else:costs.update(d)
  costs['same_path']+=int(not eb and not invalid)
  out.append([a['seed'],eb,l,r,a['status'],b['status'],refs[i][3],refs[i+1][3]])
 return costs,out
def review(name,cores,loader=chunk):
 t=time.monotonic();cfg=lock(name)
 if cfg['pool']=='hist':
  bank=old.unbind(old.lock('history')['old'])['pool'];assigned=[r['seed']for r in bank]
 else:assigned=ids(cfg['pool'])
 assigned=assigned[cfg['start']:cfg['start']+cfg['n']]
 assert len(set(assigned))==cfg['n']and sig(assigned)==cfg['order']
 rows=readtab('worlds-'+name);tim=Counter();ind=[];root=U/'accepted'/name
 paths=sorted(root.glob('*.gz'))
 for p in paths:assert read(p)['mode']==fh(X/(name+'.json'))
 with ProcessPoolExecutor(cores)as pp:
  for k,(costs,out)in enumerate(pp.map(loader,paths),1):
   guard();tim.update(costs);ind+=out
   if k%16==0:update('review-'+name,k,len(paths),t)
 assert len(ind)==len(rows)==len(assigned)
 for expected,(s,e,l,r,v,w,h,g),u in zip(assigned,ind,rows,strict=True):
  assert expected==s==int(u['seed'])and u['statusL']==v and u['statusC']==w
  assert u['hashL']==h and u['hashC']==g
  assert len(e)==int(u['changed'])and str((e or [''])[0])==u['first']
  for key in l:assert str(l[key])==u[key+'L'] and str(r[key])==u[key+'C']
 orig=read(X/(name+'-summary.json'));recalc={}
 for key,stats in orig.items():
  pairs=[(a[2][key],a[3][key])for a in ind]
  z=np.array([q for q in pairs if '?'not in q]);diff=z[:,1]-z[:,0]
  assert len(diff)==stats['n'] and stats['assigned']==len(ind)
  assert int(sum(diff>0))==stats['saved']and int(sum(diff<0))==stats['lost']and int(diff.sum())==stats['net']
  assert z.sum(0).tolist()==[stats['knownL'],stats['knownC']]and abs(np.mean(diff)-stats['delta'])<1.e-13
  bounds=[np.mean([(u if b=='?'else b)-(1-u if a=='?'else a) for a,b in pairs])for u in (0,1)]
  assert bounds==[stats['lower'],stats['upper']]
  se=diff.std(ddof=1)/math.sqrt(len(diff))
  n=abs(int(diff.sum()));nd=int(np.abs(diff).sum())
  if nd:
   tail=math.fsum(math.exp(math.lgamma(nd+1)-math.lgamma(j+1)-math.lgamma(nd-j+1)-nd*math.log(2))for j in range((nd-n)//2+1))
  else:tail=1
  sample=rng('alt',name,key);reps=np.empty(3000)
  for i in range(0,len(reps),100):reps[i:i+100]=diff[sample.integers(len(diff),size=(100,len(diff)))].mean(1)
  recalc[key]=dict(n=len(diff),delta=diff.mean(),wald=diff.mean()+np.array([-1.96,1.96])*se,boot=np.quantile(reps,[.025,.975]),exact=min(1.,2*tail),unknown=len(ind)-len(diff),both_lost=int(sum((z==0).all(axis=1))))
 put(X/f'audit-{name}.json',dict(recalc=recalc,cost=tim,roots=sig(ind),table=fh(X/'tables'/('worlds-'+name+'.csv')),config=fh(X/(name+'.json'))))
 update('review-'+name,len(paths),len(paths),t)
 print(name,tim['full_fights'],recalc['clear2'])
if __name__=='__main__':
 with job():
  for k in sys.argv[2:]:review(k,int(sys.argv[1]))
