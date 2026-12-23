"""Archive-only REP-11 sanity replay. Verify every binary before deserialization.
Select pure original sampler functions with AST so legacy setup cannot create directories.
"""
from refbase import *
import pickle,struct,zlib,ast,torch,network,features,itertools
from concurrent.futures import ThreadPoolExecutor
from network import Value,packed
def original(path,names):
 file=R/f'engine/{path}.py'
 tree=ast.parse(file.read_text('utf-8'));tree.body=[n for n in tree.body if getattr(n,'name',None)in names]
 assert len(tree.body)==len(names)
 exec(compile(tree,str(file),'exec'),globals())
original('ActOne/learning',['natural','loss','probability','dev_panel','predict_panel'])
original('ActOneNatural/compact',['World','unpack_graph'])
def verified(d):
 p=A/d['path'];assert p.is_relative_to(A)and '..'not in p.parts
 a=p.read_bytes();assert len(a)==d['size']and sha(a)==d['sha256'],p
 return a
def index(d):return orjson.loads(gzip.decompress(verified(d)))
def checked(rows):
 with ThreadPoolExecutor(3)as ex:
  for i in range(0,len(rows),128):
   if not i%1024:print(i,len(rows),safe()['ram'],now(),flush=True)
   for b in ex.map(verified,rows[i:i+128]):yield pickle.loads(b)
def weights(d):
 z=torch.load(io.BytesIO(verified(d)),weights_only=False,map_location='cpu')
 assert z['step']==d['step']
 m=Value();m.load_state_dict(z['model'])
 return m.eval().cuda(),z
def historical():
 torch.set_num_threads(1);torch.backends.cuda.matmul.allow_tf32=False
 c=E/'m1-rep-11c';a=E/'m1-rep-11a'
 abi=read(c/'model-index.json');curve=read(c/'B-XL-curve.json')
 assert min(curve,key=lambda r:r['score'])['step']==32000 and curve[-1]['step']==32768
 report=read(c/'development.json')['B-XL@best'];data=read(c/'data-index.json')
 oldidx=index(data['old_manifest']);dev=[];nold=0
 for j,rows in enumerate(checked([d['cache']for d in oldidx])):
  for r in rows:
   if r[1]=='dev':dev.append(r)
   elif j<1024:nold+=int(r[4]is not None)
 assert nold==14335 and len(dev)==8192
 panel=dev_panel(dev[:2048]);all_dev=dev_panel(dev);del dev
 an=read(a/'model-index.json')['checkpoints']
 ab=[r for r in read(a/'training-curves.json')if r['arm']=='B']
 results={}
 for name,d in [('B1792',an['B/best']),('B2048',an['B/latest']),('XL32000',abi['checkpoints']['B-XL/best'])]:
  m,z=weights(d);pn,pc,bn,bc=predict_panel(m,panel,'cuda')
  row=next(r for r in (curve if name.startswith('XL')else ab)if r['step']==d['step'])
  assert abs(bn-row['dev_natural_bce'])<2e-5 and abs((bn+bc)/2-row['score'])<2e-5
  results[name]=dict(sha=d['sha256'],step=d['step'],natural=bn,branch=bc,joint=(bn+bc)/2,archived=row['score'])
 assert min(ab,key=lambda r:r['score'])['step']==1792 and d['sha256']==OLD
 pn,pc,bn,bc=predict_panel(m,all_dev,'cuda')
 record=index(report['predictions']);assert len(record['old'])==len(pn)==16382
 err=max(abs(p-x[-1])for p,x in zip(pn,record['old']))
 ranks=[];pairs=[];gains=[];top=base=0
 for (w,b,i,ys,k,site),ref0 in zip(all_dev[3],record['cf'],strict=True):
  assert (w,b,ys,k,site)==tuple(ref0[t]for t in ('world','boss','observed','base','step'))
  p=pc[i:i+len(ys)];err=max(err,np.max(np.abs(p-ref0['predicted'])))
  assert p.argmax()==np.argmax(ref0['predicted'])
  y=ys[p.argmax()];top+=y;base+=ys[k];gains.append(y-ys[k]);diff=[]
  for u,v in itertools.combinations(range(len(ys)),2):
   if ys[u]==ys[v]or ys[u]is None or ys[v]is None:continue
   x=(ys[u]-ys[v])*(float(p[u])-float(p[v]))
   diff.append(float(x>0)+.5*(x==0))
  if diff:ranks.append(np.mean(diff));pairs.extend(diff)
 assert err<2e-5 and (top,base,len(ranks),len(pairs),len(gains))==(537,507,410,1349,1081)
 assert abs(np.mean(ranks)-report['historical']['menu_accuracy'])<1e-10
 results['historical']=dict(natural=len(pn),menus=len(gains),discordant=len(ranks),pairs=len(pairs),rank=np.mean(ranks),top=top,base=base,saved=gains.count(1),lost=gains.count(-1),max_error=err)
 put(Z/'archive/cold.json',results);print(results,flush=True)
 del all_dev,m,z
 return panel,abi,curve,data
def initial(panel,abi,curve,data):
 refs=[d['compact']for d in index(read(E/'m1-rep-11c/historical-cache-audit.json')['historical_compact'])]+[d['packed']for d in index(data['increment_manifest'])]
 assert len(refs)==16384
 train=[]
 for j,shard in enumerate(checked(refs)):
  assert Path(refs[j]['path']).name==f'{4120000000+j*16}.json.pkl'
  train.extend(World(shard,r)for r in shard.pop('entries'))
 assert len(train)==229345
 rng=random.Random(1117);torch.manual_seed(1117)
 m=Value().cuda()
 assert sha(b''.join(t.detach().cpu().numpy().tobytes()for t in m.state_dict().values()))==abi['common_initial']
 opt=torch.optim.AdamW(m.parameters(),lr=.001,weight_decay=.001);losses=[];initial={}
 for i in range(256):
  items=[];y=[]
  for _ in range(96):
   s,v=rng.choice(train).draw(rng);items.append(s);y.append(v)
  p=packed(items,'cuda');v=torch.nn.functional.binary_cross_entropy_with_logits(m(*p),torch.tensor(y,device='cuda',dtype=torch.float32))
  if i==0:initial=dict(labels=sig(y),tensors=[sha(x.cpu().numpy().tobytes())for x in p],loss=v.item())
  opt.zero_grad();v.backward();torch.nn.utils.clip_grad_norm_(m.parameters(),2.);opt.step();losses.append(v.item())
 pn,pc,bn,bc=predict_panel(m,panel,'cuda')
 result=dict(first=initial,pins=sig(refs),verified=len(refs),training=len(train),steps=256,natural=bn,branch=bc,train=np.mean(losses),archive=curve[0])
 result['max_delta']=max(abs(x-curve[0][k])for x,k in zip((bn,bc,np.mean(losses)),('dev_natural_bce','dev_group_cf_bce','train_bce')))
 put(Z/'archive/first256.json',result);print(result,flush=True)
if __name__=='__main__':
 with lock('historical'):
  check();start=now();initial(*historical())
  put(X/'history.json',dict(start=start,finish=now(),cold=read(Z/'archive/cold.json'),prefix=read(Z/'archive/first256.json'),code=fh(Path(__file__))))
