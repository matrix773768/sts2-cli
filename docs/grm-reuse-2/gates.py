"""Coordinator only. Scoring roster held separately from public case identifiers."""
from common import *
def rows(labels):
 for tag in labels:
  yield from names(tag)
  if tag=='pilot':yield names('pilot')[2]+'-a'
def bind(dev):
 if dev:codecheck('plan')
 else:codecheck('freeze')
 tags=('pilot','train','dev')+(()if dev else ('main','active','stream'))
 old=unpack(D/'exclusions.gz');codes=set(old['ids']);known=set(old['blocks']);nonces=set()
 signed_data={};models={};stages={};private={};extra={};support={}
 tick=time.monotonic();items=list(rows(tags))
 for i,c in enumerate(items):
  for prefix in ['public','support','private']:
   f=path(prefix,c);a=block(f)
   if prefix=='private':
    private[c]=a['hash'];continue
   val=load(f)
   if prefix=='public':
    signed_data[c]=a['hash'];nonce=int(val['nonce'][1]);assert nonce not in nonces;nonces.add(nonce)
    for key in val['id']:
     assert int(key)not in codes;codes.add(int(key))
   else:support[c]=a['hash']
   for k in ('lx','mx','ax','x','pool'):
    if k not in val:continue
    for matrix in val[k]:
     token=sha(matrix.tobytes());assert token not in known,(c,k);known.add(token)
     if k in ('lx','mx','ax'):
      partial=sha(matrix[:,:24].tobytes());assert partial not in known
      known.add(partial)
  net=path('model',c);m=block(net);assert m['support']==support[c]
  models[c]=[signed_data[c],m['hash']]
  if c in names('stream'):stages[c]=[block(path('transition/'+str(h),c))['hash']for h in range(1,13)]
  if c in names('active'):extra[c]=block(path('oracle',c))['hash']
  if i%20==0 or i+1==len(items):progress('bind-'+str(dev),i+1,len(items),tick,'gates.py '+' '.join(sys.argv[1:]))
 public=dict(at=now(),bound=models,added=stages,private=private,support=support,pool=extra,held=fh(D/'exclusions.gz'),
  identities=len(codes)-len(old['ids']),inputs_plus_prefixes=len(known)-len(old['blocks']),environments=len(items))
 if dev:signed('development',dict(**public,files=filegroup('plan.json gates.py solve.py choose.py')))
 else:
  # Separate scorer roster before any evaluation submission: selective field reads only.
  assert not (D/'pred/main').exists()
  stream=io.StringIO(newline='');w=csv.writer(stream,lineterminator='\n');w.writerow(['env','case','layer'])
  for c in names('main'):
   with np.load(path('private',c),allow_pickle=False)as v:
    code,layer=v['id'],v['layer']
   assert np.bincount(layer).tolist()==[64]*4 and np.array_equal(code,load(path('public',c))['id'])
   w.writerows((c,str(q),LAYERS[int(l)])for q,l in zip(code,layer))
  token=put(D/'private/roster.csv',stream.getvalue())
  signed('delivered',dict(**public,roster=token,files=filegroup('freeze.json gates.py')))
 print('checked',len(items),public['inputs_plus_prefixes'])
def freeze():
 codecheck('development');codecheck('plan');decision=codecheck('selection')
 assert protected()==js('baseline.json')['protection']
 assert all(not path('public',c).exists()for c in rows(['main','active','stream']))
 forests={}
 for i in range(7):
  u,v=(path('trees/train',m+str(i))for m in 'DE')
  assert np.array_equal(load(u)['worlds'],load(v)['worlds'])
  for f in (u,v):forests[f.stem]=fh(f)
 assert fh(TMP/'engine.dll')==js('plan.json')['dll']
 files=filegroup('gates.py choose.py STUDY.md judge.py analysis2.py panels.py timing.py selection.json development.json plan.json handoff/kit/score.py')|js('plan.json')['files']|js('baseline.json')['files']
 signed('freeze',dict(at=now(),trees=forests,selected=decision['selected'],files=files,seeds=SEEDS,primary='E-D paired MV K32',bounds='E-H I, E-B U, lower endpoint > -3 pp',tier='L+'))
 print('locked',now(),fh('freeze.json'))
def close():
 codecheck('freeze');d=codecheck('delivered');t=time.monotonic()
 out={}
 for tag in ('main','active','stream'):
  group={}
  for i,c in enumerate(names(tag)):
   f=path('pred/'+tag,c)
   assert fh(path('model',c))==d['bound'][c][1]
   b=block(f);group[c]=b['hash']
   if tag=='main':assert b['inputs']==d['bound'][c]
   else:assert b['model']==d['bound'][c][1]
  out[tag]=group
  progress('close-'+tag,len(group),len(group),t,'gates.py close')
 assert not (D/'scores').exists()and fh(D/'private/roster.csv')==d['roster']
 signed('submission',dict(at=now(),**out,files=filegroup('freeze.json delivered.json')))
 print(now(),fh('submission.json'))
if __name__=='__main__':
 jobname=sys.argv[1]
 with job('lock-'+jobname):{'development':lambda:bind(True),'delivery':lambda:bind(False),'freeze':freeze,'close':close}[jobname]()
