"""Lossless packed legacy states. Source facts stay in their original instance order."""
from refbase import *
import features,xlbase
env()
N=32768;BS=128;M=64
def graph(x):
 a,g=x;l,w=a.shape[:2];assert l<=16 and w<=7
 p=np.zeros((16,7,7),np.float32);p[:l,:w]=a
 q=np.zeros((16,7),np.uint8);q[:l,:w]=np.packbits(g!=0,axis=2,bitorder='little')[:,:,0]
 return p,q
class Pack:
 def __init__(self):
  self.banks=[(np.zeros((1,10),np.int16),np.zeros((1,25),np.float32),np.array([3],np.uint8))]
  self.m=[];self.a=[];self.offset=1;self.lines=[];self.n=0;self.root=[]
 def add(self,w,states):
  f=features.Family(w['cards'],w['maps'])
  m={};items=[]
  for s in states:
   pos,mp,res,bs,bm,ph=f.state(s)
   assert len(pos)==len(s['deck'])+len(s['relics'])+len(s['potions'])<=M
   assert res[4]*16==s['floor'] and bs==features.boss_features(s['boss'])[0]and ph==features.tok('phase/'+s['phase'])
   if id(mp)not in m:
    m[id(mp)]=len(self.m);mm,aa=graph(mp);self.m.append(mm);self.a.append(aa)
   self.lines.append((pos.astype(np.int32)+self.offset,m[id(mp)],res,bs,bm,ph))
   items.append((f,(pos,mp,res,bs,bm,ph)))
  f.finish();self.banks.append(f.bank);self.offset+=len(f.bank[0])
  return items
 def arrays(self):
  tt,nn,gg=(np.concatenate(q)for q in zip(*self.banks))
  ids,idx,res,bs,bm,ph=zip(*self.lines)
  v=np.zeros((len(ids),M),np.int32)
  for i,r in enumerate(ids):v[i,:len(r)]=r
  return dict(tags=tt.astype(np.int16),numbers=nn,kind=gg.astype(np.uint8),ids=v,gid=np.array(idx,np.int32),maps=np.stack(self.m),adj=np.stack(self.a),res=np.stack(res),boss=np.array(bs,np.int32),moves=np.stack(bm),phase=np.array(ph,np.int32))
def expand(a,i,trim=False):
 ids=a['ids'][i];mid=a['gid'][i];ma=a['maps'][mid];ed=a['adj'][mid]
 g=np.unpackbits(ed[...,None],axis=-1,count=7,bitorder='little').astype(np.float32);g/=np.maximum(g.sum(-1,keepdims=True),1)
 if trim:
  e=(ids!=0).sum(-1).max()
  l,w=np.nonzero((ma[:,:,:,0]!=0).any(0))
  l=int(l.max())+1 if len(l)else 1;w=int(w.max())+1 if len(w)else 1
  ma=ma[:,:l,:w];g=g[:,:l,:w,:w];ids=ids[:,:e]
 return [a['tags'][ids].astype(np.int32),a['numbers'][ids],a['kind'][ids].astype(np.int32),ma,g,*[a[k][i]for k in ('res','boss','moves','phase')]]
def encode(a):
 f=io.BytesIO();np.savez(f,**a);return gzip.compress(f.getvalue(),compresslevel=1,mtime=0)
def decode(r):
 with np.load(io.BytesIO(gzip.decompress(verify(r).read_bytes())),allow_pickle=False)as f:return dict(f)
@lru_cache(3)
def snap(s):return xlbase.Snap(s)
def extract(s,i):
 r=s.one(i);w=xlbase.source(r)['world'];assert w['world']==r['seed']
 ev=w['act2_milestones'].get('boss1');cut=4*ev['step']-1 if ev else 4*w['steps']
 y1=int(bool(ev));y2=int(w['status']=='Boss2Clear')
 assert y1>=y2 and w['status']==r['status']and y1==int(any(f['room']=='Boss'and f['win']for f in w['settled']))
 common=[];picked=[];nodes=[];seen=set()
 for row in w['rows']:
  t=row['step']
  if 4*t>=cut:break
  assert row['ov_pre']['act']==1
  def take(key,value,track):
   assert value and key not in seen;seen.add(key);track.append((key,value))
  take(4*t,row['pre'],common)
  if 4*(t+1)<cut:take(4*t+2,row['post'],common)
  pre=row['pre'];sig0=(pre['floor'],pre['pos'])
  if not t or pre['phase']=='MapChoice':
   if len(nodes)<2 or (nodes[-1][1]['floor'],nodes[-1][1]['pos'])!=sig0:nodes.append((4*t,pre))
  if row['opts']and 4*t+1<cut:
   a=row['action'];state=row['opts'][a]
   assert a==row['ov']['base']and state['phase']=='AfterCardChoice'and state['floor']==pre['floor']
   take(4*t+1,state,picked)
 assert nodes and common and nodes[0][0]==0
 sample=random.Random(r['seed']+8751).sample(common,min(24,len(common)))
 return r,w,(sample,picked,nodes),dict(root=alias(r['seed']),raw_input=r['ref'][3],cut=cut,first=y1,both=y2,raw=len(common),natural=[k for k,_ in sample],chosen=[k for k,_ in picked],node=[k for k,_ in nodes])
def chunk(first):
 path=Z/f'bank/train/{first:05}.json'
 if path.exists():return ref(path)
 t0=time.time();p=Pack();rows=[];s=snap('n32768')
 for i in range(first,first+BS):
  r,w,lists,meta=extract(s,i)
  states=[v for seq in lists for _,v in seq]
  meta.update(start=len(p.lines),digest=sig(states),empty=sum(x['boss']is None for x in states))
  p.add(w,states);rows.append(meta)
 a=p.arrays()
 store=path.with_suffix('.npz1');put(store,encode(a))
 put(path,dict(data=ref(store),shape={k:list(v.shape)for k,v in a.items()},rows=rows,cpu=time.process_time(),wall=time.time()-t0,code=fh(Path(__file__))))
 return ref(path)
def parity():
 import torch,network
 m=legacy();count=Counter();err=[];accepted=[]
 for name in ['n32768','development']:
  s=snap(name)
  for i in [0,1,2,5,9,11,17,21,35,40,57,78,111,175,256,len(s)-1]:
   r,w,seq,meta=extract(s,i);p=Pack()
   sample,picked,nodes=seq
   items=p.add(w,[v for l in seq for _,v in l])
   a=p.arrays();truth=features.batch(items);got=expand(a,np.arange(len(items)),True)
   for u,v in zip(truth,got,strict=True):np.testing.assert_array_equal(u,v)
   data,lab,_=s.views(i)
   assert len(sample)==min(meta['raw'],24)
   assert lab['y'][0]==meta['first']and lab['y'][2]==meta['both']
   assert [4*lab['index'][j][0]+1 for j in lab['selected']if 4*lab['index'][j][0]+1<meta['cut']]==meta['chosen']
   count.update(worlds=1,states=len(items),tensors=len(got),choices=len(picked))
   accepted.append(sig(meta))
   with torch.no_grad():
    x=m(*network.packed(items,'cpu')).sigmoid().numpy();y=m(*(torch.from_numpy(v)for v in got)).sigmoid().numpy()
   np.testing.assert_array_equal(x,y)
 for act in (1,2):
  for d in [r for r in panel()if r['act']==act][:12]:
   path,h,_=d['refs'][d['base']];assert fh(L/path)==h
   w=read(L/path)['world'];r=next(r for r in w['rows']if r['step']==d['step'])
   p=Pack();items=p.add(w,r['opts']);got=expand(p.arrays(),np.arange(4),True)
   for u,v in zip(features.batch(items),got,strict=True):np.testing.assert_array_equal(u,v)
   with torch.no_grad():x=m(*(torch.from_numpy(v)for v in got)).sigmoid().numpy()
   old=next(r for r in read(Z/'baseline/menu.gz')if r['root']==alias(d['seed']))
   np.testing.assert_array_equal(x,old['raw']);assert x.argmax()==d['base']
   count.update(menus=1,slots=4,empty_menus=int(not r['pre']['boss']))
 put(Z/'bank/parity.json',dict(counts=count,draw_digest=sig(accepted),max_error=0,localization={k:fh(R/f'localization_eng/{k}.json')for k in features.RULES},code=fh(Path(__file__))))
 print('parity',count,now())
def training():
 s=snap('n32768')
 for n in [8192,16384,32768]:
  sub=snap('n'+str(n))
  assert sub.meta['worlds']==s.meta['worlds'][:n]and sub.meta['blocks']==s.meta['blocks'][:len(sub.meta['blocks'])]
 refs=[];allrows=[]
 with ProcessPoolExecutor(max_workers=6)as ex:
  for k,r in enumerate(ex.map(chunk,range(0,N,BS))):
   v=load(r);assert v['code']==fh(Path(__file__));verify(v['data'])
   refs.append(r);allrows+=v['rows']
   if k%16==15:print('bank',len(allrows),now(),safe()['free'])
 assert len(allrows)==len({r['root']for r in allrows})==N
 denied={r['root']for r in read(Z/'baseline/menu.gz')+read(Z/'baseline/natural.gz')}
 assert not denied.intersection(r['root']for r in allrows)
 put(Z/'bank/training.json',dict(refs=refs,root_order=sig([r['root']for r in allrows]),snapshot=s.digest,parity=ref(Z/'bank/parity.json')))
 put(X/'training-roots.gz',allrows)
 print('training',N,now())
if __name__=='__main__':
 with job('R1 pack'):
  if not (Z/'bank/parity.json').exists():parity()
  if 'train'in sys.argv:training()
