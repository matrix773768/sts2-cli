"""Check ancestor memberships, physical masks, projections and final parent readouts."""
from db import *
import brlabels as bl,brfeatures as bf,brpolicy as bp,brdata
def load(k='fit'):
 with np.load(P/f'tensors/{k}-network.npz')as z:return {l:z[l]for l in z.files}
def views(k='fit',growth=True):
 a=[r['view'] for _,r in brdata.sourcebank(k)]
 if k=='fit' and growth:a+=[read(P/f'tasks/fitGrowth/{j:05d}.gz')['summary']['view']for j in range(512)]
 return a
def score(p,y):
 ok=np.isfinite(y).all(1);p=p[ok];y=y[ok]
 a,b=np.triu_indices(4,1);pair=y[:,a]-y[:,b];d=p[:,a]-p[:,b];v=pair!=0
 return dict(n=len(y),brier=float(((p-y)**2).mean()),pairMAE=float(abs(pair-d).mean()),flipEligible=int(v.sum()),nonTie=float(((d*pair)>0)[v].mean()),tie=float((d[v]==0).mean()),takenSuccess=float(y[np.arange(len(y)),p.argmax(1)].mean()),skip=float((p.argmax(1)==3).mean()),within=float((bf.center(y)-bf.center(p)).__pow__(2).mean()))
def predict(d,net,arm):
 x=bf.mask(bf.normalize(d['x'],net.norm),arm).astype(float)
 return np.mean([bp.probability(bp.forward(x,z)[...,0])for z in net.owner[arm]],0)
def check():
 import bv
 a=bp.Player('fit');assert old.lock('protocol')['head']==read(D/'closed.json')['base']
 assert [x['id']for x in old.readtab('catalogue')]==[r['id']for r in a.programs]
 assert read(P/'closed.json')==read(D/'closed.json')
 report=[];src=[];seen=set();hist=read(P/'pre-v2.gz')
 hist=set(hist)
 for k in ['discovery','fit','development']:
  rr=list(brdata.sourcebank(k));s=[r['r']['seed']for i,r in rr]
  assert len(set(s))==len(s) and not seen.intersection(s);seen.update(s)
  for i,r in rr:
   assert [int(x['win'] is not None)for x in r['labels']]==r['mask']
   for path,h,_ in r['refs']:assert fh(ROOT/path)==h
   src.append(dict(section=k,slot=i,seed=r['r']['seed'],legacy=int(bool(r['r']['old'])),base=r['r']['base'],valid=sum(r['mask']),query=r['r']['query'],prefix=r['prefix'],versions='|'.join('original' if (not path.startswith('grm-bridge-1/') or path.split('run01/')[-1]in hist or r['r']['seed']==2021131487 or path==('grm-bridge-1/run01/'+r['r']['path'])) else 'order-v2' for path,h,_ in r['refs'])))
  if k=='discovery':continue
  d=load(k);re=bl.records(k)
  assert np.array_equal(d['seeds'],[v[-1]for v in re]) and list(d['seeds'][:len(s)])==s
  if k=='fit':
   gr=set(d['seeds'][len(s):].tolist());assert len(gr)==512 and gr<=set(s)
   for i,w in enumerate(re[len(s):]):
    u=read(P/f'tasks/fitGrowth/{i:05d}.gz')['summary']['source']
    src.append(dict(section='growth',slot=i,seed=u['seed'],legacy=int(bool(u['old'])),base=u['base'],query=u['query'],prefix=u['prefix']))
  for i in range(0,len(re),64):
   x=bf.gather([b[0]for b in re[i:i+64]],a.programs,a.table)[0]
   assert np.array_equal(d['x'][i:i+64],x,equal_nan=True)
  for i,(_,y,aux,g,_) in enumerate(re):
   assert np.array_equal(np.asarray(y),d['y'][i],equal_nan=True)
   for j,(t,m)in enumerate(aux):
    assert np.array_equal(bf.battle(t),d['c'][i,j]) and np.array_equal(m,d['a'][i,j],equal_nan=True)
   if g:assert np.array_equal(d['g'][i,g[0]],np.array(g[1][[2,1]],'f'))
  for arm in ARMS[1:]:
   v=score(predict(d,a,arm),d['y']);oldv=next(z for z in old.readtab('learning')if z['arm']==arm and z['split']==k)
   print(k,arm,v['brier'],v['nonTie'])
   for name in ['n','flipEligible','brier','pairMAE','nonTie','takenSuccess','skip']:assert abs(v[name]-float(oldv[name]))<1e-6,(name,v,oldv)
   report.append(dict(split=k,arm=arm,missingX=int(np.isnan(d['x']).sum()),validNet=int(np.isfinite(d['a'][...,0]).sum()),validGrowth=int(np.isfinite(d['g'][...,0]).sum()),**v))
 assert len(seen)==2816 and seen.isdisjoint(old.ids('menu')) and seen.isdisjoint(old.ids('natural'))
 tab('parents',src);tab('reproduction',report)
def split():
 d=load();s=list(map(int,d['seeds'][:2048]));g=set(d['seeds'][2048:])
 heritage={z['r']['seed']:bool(z['r']['old'])for i,z in brdata.sourcebank('fit')}
 cuts=[]
 for growth in [True,False]:
  z=sorted([i for i,t in enumerate(s)if (t in g)==growth],key=lambda i:(heritage[s[i]],sig([HEAD,'sel',s[i]])))
  assert len(z)%4==0;cuts.extend(z[::4])
 train=[i for i in range(2048)if i not in cuts]
 assert len(cuts)==512 and len(train)==1536
 tag('split',dict(select=sorted(cuts),train=train,gselect=[i for i,t in enumerate(d['seeds'][2048:])if s.index(t)in cuts],gtrain=[i for i,t in enumerate(d['seeds'][2048:])if s.index(t)in train],folds=rng('internal').permutation(len(train))%4,inner=old.rng('early').permutation(2048)%5,seedDigest=sig(d['seeds'])))
if __name__=='__main__':
 with job():
  if sys.argv[1]=='check':check()
  else:split()
