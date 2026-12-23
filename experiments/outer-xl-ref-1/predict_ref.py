"""Freeze all probabilities, slot order and identifiers independently of suffix outcomes."""
from refbase import *
import features,network,torch
import xlbase,xlpack,xlnet,xlci
env()
def lp(a,root):
 w=a['world'];t=root['step'];r=next(r for r in w['rows']if r['step']==t);q=next(q for q in a['query']if q['step']==t)
 assert a['forced']is None and a['verified']and a['verification']=='FULL'
 assert q['hash']==root['query']and q['offers']==root['cards']and q['boss']==root['boss']
 assert r['action']==w['tape'][t]==r['ov']['base']==root['base']
 assert [i for i,k in enumerate(r['menu'])if i!=r['mask']and k.startswith('PickCardReward')]==list(range(4))
 assert 'None'in r['menu'][3]and all('Some'in r['menu'][i]for i in range(3))
 assert sig([w['tape'][:t],r['menu'],r['offers'],r['ov_pre'],q])==root['prefix']
 assert all(x and x['phase']=='AfterCardChoice'and x['boss']==r['pre']['boss']and x['floor']==r['pre']['floor']for x in r['opts'])
 assert [len(x['deck'])-len(r['pre']['deck'])for x in r['opts']]==[1,1,1,0]
 assert r['pre']['boss']in (q['boss'],None)
 return r,q
def vals(m,f,states):
 pairs=[(f,f.state(x))for x in states];f.finish()
 with torch.no_grad():v=m(*network.packed(pairs,'cpu')).sigmoid().double().numpy()
 assert np.isfinite(v).all()
 return v
def old_menu(roots):
 m=legacy();rows=[]
 for j,root in enumerate(roots):
  path,h,sign=root['refs'][root['base']];p=L/path
  assert L in p.resolve().parents and fh(p)==h
  a=read(p);w=a['world']
  assert sign==a['signature']and root['seed']==a['seed']
  r,q=lp(a,root)
  f=features.Family(w['cards'],w['maps']);v=vals(m,f,r['opts'])
  rows.append(dict(root=alias(a['seed']),binding=root['prefix'],step=root['step'],act=root['act'],source=root['source'],L=root['base'],skip=3,
   REP5=r['base'],raw=v,old=int(v.argmax()),ties=int(sum(v==v.max()))-1,projected=True,old_boss=r['pre']['boss'],public_boss=q['boss'],
   floor=r['pre']['floor'],after=q['after'],cards=q['offers'],state_hash=sig([r['pre'],r['opts']]),slots=r['menu']))
  if j%100==0:print('old menu',j,now())
 return rows
def natural_keys():
 return [[i,t,k,w,act,floor,idx]for i,t,k,w,_,_,act,floor,_,_,idx in xlci.natural()]
def dev_states():
 curve=read(Y/'partitions.json')['curve'];snap=xlbase.Snap('development')
 a,rows=xlpack.readbank('curve');del a
 ids=natural_keys();start=0
 for j,i in enumerate(curve):
  rec=snap.one(i);e=xlbase.source(rec);w=e['world'];r=rows[j]
  assert rec['seed']==e['seed']==r['seed']and rec['ref'][3]==r['origin']
  out=[];states=[];by={rr['step']:rr for rr in w['rows']}
  while start<len(ids)and ids[start][0]==j:
   key=ids[start];_,t,k,wt,act,floor,idx=key
   line=dict(root=alias(e['seed']),id=key)
   if act==1 and t<(r['events'][0]if r['events'][0]!=None else r['events'][3]):
    rr=by[t//4];assert t%4==k
    if k:assert rr['action']==rr['ov']['base']
    state=rr['opts'][rr['action']]if k else rr['pre']
    assert state['floor']==floor and (not k or state['phase']=='AfterCardChoice')
    line['state']=sig(state);states.append(state)
   out.append(line);start+=1
  yield e,out,states
 assert start==len(ids)
def old_dev():
 m=legacy();allrows=[]
 for j,(a,rows,states) in enumerate(dev_states()):
  w=a['world']
  if states:
   x=iter(vals(m,features.Family(w['cards'],w['maps']),states))
   for l in rows:
    if 'state'in l:l['raw']=float(next(x))
  allrows+=rows
  if j%128==0:print('old natural',j,now())
 return allrows
def newer(roots,n):
 a,rows=xlpack.readbank('menu')
 for r,k in zip(roots,rows,strict=True):
  assert all(r[key]==k[key]for key in ('seed','source','step','base','act'))and k['origin']==r['refs'][r['base']][1]
 assert np.all(a['disc'][:,8]==1)and len(a['disc'])==4*len(roots)
 t=xlnet.tensors(a,'cuda')
 ix=torch.arange(len(a['disc']),device='cuda')
 def run(m):
  outs=[]
  with torch.no_grad():
   for u in ix.split(192):
    pad=torch.zeros(192,dtype=torch.long,device='cuda');pad[:len(u)]=u
    outs.append(torch.stack(m(*xlnet.batch(t,pad))).sigmoid()[:,:len(u)])
  return torch.cat(outs,1).cpu().numpy()
 nm=f'n{n}';proof=read(Y/f'fits/{nm}/complete.json')
 assert proof['design']==XLH
 z={}
 for a,kind in [('XS-Ref','parent')]+[('Sd',q)for q in ['parent','MC','TD50','TD80','TD95']]:
  for i in range(3):
   fit=Y/f'fits/{nm}/{a}-{i}-{kind}/result.json'
   for tag in ('best','last'):
    r=read(fit)['outcomes'][tag];g=verify(r['weights'],Y)
    w=torch.load(g,map_location='cpu',weights_only=True)
    m=xlnet.model(a).cuda().eval();m.load_state_dict(w.get('weights',w))
    h=run(m);assert np.isfinite(h).all()
    cold=np.load(verify(r['cold'],Y),allow_pickle=False)
    diff=np.abs(cold[-len(ix):]-h[1]).max()
    assert diff<1e-6,diff
    # Keep original action readout without any numerical round-trip.
    h[1]=cold[-len(ix):]
    if a=='XS-Ref':assert np.allclose(h[0],h[1],atol=1e-6)
    key=f'{a}-{kind}-{i}-{tag}'
    z[key]=dict(arm=a,task=kind,version=tag,seed=i,init=read(Y/'design.json')['initialization'][i],weights=r['weights'],step=r['step'],cold=r['cold'],fit=fh(fit),
     max_error=float(diff),state=h[0].tolist(),action=h[1].tolist(),dev=cold[:-len(ix)].tolist())
  print(a,kind,len(z),now());safe()
 return z
def freeze(n=8192):
 k=Z/f'A{n}';d=Z/'baseline'
 roots=panel();out=[]
 for name,fun in [('menu',lambda:old_menu(roots)),('natural',old_dev),('xl',lambda:newer(roots,n))]:
  p=(k if name=='xl'else d)/(name+'.gz')
  if not p.exists():put(p,fun())
  out.append(ref(p))
 keys=[alias(r['seed'])for r in roots]
 assert keys==[v['root']for v in load(out[0])]
 put(k/'predictions.json',dict(input=fh(Y/'menu/panel.gz'),root_order=keys,slots=[0,1,2,3],old=OLD,files=out,ids=fh(Z/'identity.json'),code=fh(Path(__file__))))
 print('frozen',fh(k/'predictions.json'),now())
if __name__=='__main__':
 with job('freeze'):freeze(*map(int,sys.argv[1:]))
