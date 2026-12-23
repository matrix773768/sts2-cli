"""Independent raw and sign audit of the new development streams, with full proof-count checks."""
from audit2 import inspect_path
from base2 import *
from pilot2 import result
def revive(p):
 b=read(p);cnt=Counter();short=[]
 for task,r,v in zip(b['tasks'],b['refs'],b['reads'],strict=True):
  m,c,a,ed=inspect_path(r)
  assert v['hash']==r[3]and v['metrics']==m and v['status']==a['status']and v['seed']==a['seed']==r[0]
  if a['status']!='NativeFailure':
   assert not a['model']
   if type(task)==int:assert a['seed']==task and not ed and not a['forced']
   else:
    assert a['seed']==task['s']and ed==[task['step']]
    t=task['step'];assert a['forced']==[t,task['pick'],task['pre']]
    assert a['world']['tape'][t]==task['pick']
    g=next(x for x in a['world']['rows']if x['step']==t)
    assert g['ov']['base']!=task['pick']and next(z for z in a['query']if z['step']==t)['hash']==task['pre']
  cnt['reader_ns']+=v['reader_cpu'];cnt.update(c);short.append([r[0],m['clear2'],a['status'],r[3]])
 return cnt,short
def check(k,n):
 t=time.monotonic();ps=sorted((U/'accepted'/k).glob('*.gz'));allcounts=Counter();vs=[]
 with ProcessPoolExecutor(n)as p:
  for i,(c,x)in enumerate(p.map(revive,ps),1):
   allcounts.update(c);vs+=x;guard()
   if i%24==0 or i==len(ps):update('raw-'+k,i,len(ps),t)
 if k=='opportunities':
  cfg=lock(k);assert [v[0]for v in vs]==ids('training')[:cfg['n']]
  tab('worlds-new',[dict(seed=s,win=v,status=y,hash=h)for s,v,y,h in vs])
 else:
  cfg=lock(k);a=unbind(cfg['data']);assert len(a)==len(vs)
  assert all(x['s']==v[0]for x,v in zip(a,vs))
  l={int(r['seed']):r['win']for r in readtab('worlds-new')}
  out=[]
  for j,(r,v)in enumerate(zip(a,vs)):
   out.append(dict(job=j,task=r['exp'],seed=r['s'],step=r['step'],pick=r['pick'],base=l[r['s']],win=v[1],status=v[2],hash=v[3]))
  tab('worlds-new-branches',out)
 put(X/('audit-'+k+'.json'),dict(n=len(vs),digest=sig(vs),cost=allcounts,status=Counter(v[2]for v in vs)))
 print(k,len(vs),allcounts)
def sums():
 a=readtab('worlds-new-branches');b=readtab('worlds-copy');t=readtab('worlds-tremble');r=readtab('worlds-rare2')
 index={(v['task'],v['seed']):v for v in a};assert len(index)==len(a)
 assert len(b)+len(r)==sum(x['task']!='single'for x in a)
 for v in b+r+t:
  k=v.get('part',v.get('group','dose'));u=index[k,v.get('seed',v.get('s'))]
  assert v['L']==u['base']and v.get('change',v.get('other_run'))==u['win']and v['step']==u['step']
  if 'T'in v:
   own=v['take']=='1' if k=='dose'and 'take'in v else v['base']==v['target']
   assert v['T']==(v['L']if own else u['win'])and v['A']==(u['win']if own else v['L'])
 assert len(set(x['seed']for x in b))==len(b)
 signed=[];actual=[];complete=0
 for x,y in zip(b[::2],b[1::2],strict=True):
  assert x['seq']==y['seq'] and x['target']==y['target'] and x['other']==y['other']and x['act']==y['act']and abs(int(x['floor'])-int(y['floor']))<=4
  if '?'in [x['T'],y['T'],x['A'],y['A']]:continue
  z=int(x['T'])-int(x['A'])-int(y['T'])+int(y['A'])
  signed.append(-z if x['case']=='PerfectedStrike'else z)
  for v in [x,y]:
   pick=(v['copies']=='0')!=(v['case']=='PerfectedStrike')
   actual.append(int(v['T'if pick else 'A'])-int(v['L']))
  complete+=1
 main=next(x for x in readtab('copy-effects')if x['group']=='all')
 assert complete==int(main['pairs'])and sum(actual)==int(main['net'])and abs(float(main['contrast'])-np.mean(signed))<1e-12
 cert={}
 for label,panel,group in [('T',t,'tremble-effects'),('D',r,'rare-recheck')]:
  for f in readtab(group):
   k=f['group']
   if label=='T':
    if k not in ['declined','gate','rest','kept','all']:continue
    z=[v for v in panel if (k=='all'or (v['base']==v['target'])==(k=='kept'))and(k not in ['gate','rest']or (v['gate']=='True')==(k=='gate'))]
    d=[int(v['T'])-int(v['A'])for v in z if '?'not in [v['T'],v['A']]]
   else:
    z=[v for v in panel if v['card']=='Dominate'and k=='all-Dominate'or v['part']=='more'and k=='other-Dominate'or v['part']=='wide2'and k in [v['card'],'all-wide',v['group']]]
    d=[int(v['change'])-int(v['L'])for v in z if '?'not in [v['change'],v['L']]]
   assert len(d)==int(f['n'])and d.count(1)==int(f['saved'])and d.count(-1)==int(f['lost']),(k,len(d),f)
   cert[label+k]=[len(d),sum(d)]
 put(X/'audit-contrasts.json',dict(groups=cert,copy_net=sum(actual),matched=complete,oriented=sum(signed)))
 print(cert)
if __name__=='__main__':
 with job():
  if sys.argv[1]=='stats':sums()
  else:check(sys.argv[1],int(sys.argv[2]))
