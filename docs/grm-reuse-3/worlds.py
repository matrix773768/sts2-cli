"""Generator/label side. Explicit files for support, hidden tests, public data and target auxiliary supervision."""
from base import *
def domain(tag):
 if tag=='pilot':return 4
 if tag=='train':return 16
 if tag=='dev':return 8
 assert tag=='main'
 return codecheck('plan')['per']
def target(v):
 import syntax as g
 used=np.zeros((len(v['id']),8),'f4')
 pair=np.zeros((len(used),8,8,3),'f4')
 for i,num in enumerate(v['gold']):
  s,right,_=g.candidate(5,num);left,t,_=g.candidate(3,s)
  for l in (left,right):
   a,b,op=g.candidate(2,l)
   used[i,[a,b,t]]=1
   pair[i,a,b,0]=pair[i,b,a,0]=1
   pair[i,a,b,1]=.5 if op<3 else float(op==3)
   pair[i,b,a,1]=1-pair[i,a,b,1]
   if l==left:
    pair[i,[a,b],t,2]=1
 assert (used.sum(1)==5).all()
 return dict(active=used,pair=pair)
def issue(tag,c):
 d=codecheck('streams')
 assert d['keys']==fh(D/'private/roots.gz')
 s=unpack(D/'private/roots.gz')[c]
 assert sha(raw(s))==d['commit'][c]
 if tag=='main':
  codecheck('freeze')
  assert not (X/'submission.json').exists()
 if block(path('private',c)):return
 parent();import make
 p,t,v,o,reject=make.issue(s,domain(tag),0,0);assert not o
 assert len(set(p['id']))==len(v['gold'])
 assert all((v['layer']==j).sum()==domain(tag)for j in range(4))
 pub=save(path('public',c),p)
 save(path('support',c),t)
 if tag=='train'or(tag=='pilot'and c==names(tag)[0]):
  save(path('training_labels',c),target(v),input=pub['hash'])
 else:assert not path('training_labels',c).exists()
 save(path('private',c),v,reject=reject,public=pub['hash'])
def teach(c):
 parent()
 import teach as old
 f=path('support',c);out=path('model',c)
 if block(out):return
 t=load(f);tm=time.perf_counter()
 z,first=old.local_fit(t['lx'],t['ly'],int(t['local']))
 tb=time.perf_counter()
 r=old.records(t['mx'],t['my'],True)[0];z.update(old.prior(r))
 z.update({'big_'+k:v for k,v in r.items()})
 save(out,z,support=fh(f),seconds=[*first,time.perf_counter()-tb,time.perf_counter()-tm])
def publish(tag):
 assert tag in ('pilot','train','dev','main')
 if tag=='main':codecheck('freeze')
 ids=names(tag);t=time.monotonic()
 files={};labels={};roster0=io.StringIO(newline='');w=csv.writer(roster0,lineterminator='\n')
 w.writerow(['env','case','layer'])
 for c in ids:
  a=load(path('public',c));v=load(path('private',c))
  assert np.array_equal(a['id'],v['id'])and block(path('model',c))['support']==fh(path('support',c))
  assert len(a['id'])==4*domain(tag)
  files[c]={k:block(path(k,c))['hash'] for k in ('public','model','private','support')}
  for k,j in zip(v['id'],v['layer']):w.writerow([c,k,LAYERS[j]])
  if tag=='train'or(tag=='pilot'and c==ids[0]):labels[c]=block(path('training_labels',c))['hash']
  else:assert not path('training_labels',c).exists()
 roc=put(D/'private'/('roster-'+tag+'.csv'),roster0.getvalue())
 known=set();qu=set();nonce=set();prior=0
 # Compare opaque input block hashes. No parent answers or test labels are used.
 if tag in ('pilot','main'):
  parent();import common
  if tag=='pilot':
   for c in js(P/'roster.json')['commit']:
    old=common.load(OLD/'public'/(c+'.npz'))
    known.update(sha(i.tobytes())for i in old['x'])
    qu.update(map(int,old['id']))
   put(D/'parent-inputs.gz',dict(x=sorted(known),ids=sorted(qu)))
  else:
   x=unpack(D/'parent-inputs.gz');known.update(x['x']);qu.update(x['ids'])
 if tag in ('train','dev'):
  x=unpack(D/'parent-inputs.gz');known.update(x['x']);qu.update(x['ids'])
 prior=len(known)
 for g in ('pilot','train','dev','main'):
  for c in names(g):
   p=load(path('public',c));t0=load(path('support',c))
   token=int(p['nonce'][1]);assert token not in nonce;nonce.add(token)
   for i in p['id']:assert int(i)not in qu;qu.add(int(i))
   for a in (p['x'],t0['lx'],t0['mx']):
    for row in a:
     for m in ([24,56]if row.shape[1]==56 else [24]):
      h=sha(row[:,:m].tobytes());assert h not in known
      known.add(h)
  if g==tag:break
 signed('issued-'+tag,dict(at=now(),world=files,targets=labels,roster=roc,prior=prior,inputs=len(known)-prior,files=filegroup('base.py worlds.py streams.json')))
 print(now(),tag,len(ids),len(known),time.monotonic()-t)
def work(kind,tag,offset=0,stride=1):
 if tag!='pilot':codecheck('plan')
 if tag=='main':codecheck('freeze')
 if kind=='bind':return publish(tag)
 tm=time.monotonic();a=names(tag)[int(offset)::int(stride)]
 for i,c in enumerate(a):
  if kind=='issue':issue(tag,c)
  elif kind=='teach':teach(c)
  else:raise ValueError(kind)
  if i%4==0 or i+1==len(a):progress(kind+'-'+tag+str(offset),i+1,len(a),tm,'worlds.py '+' '.join(sys.argv[1:]))
if __name__=='__main__':
 with job('world-'+'-'.join(sys.argv[1:])):work(*sys.argv[1:])
