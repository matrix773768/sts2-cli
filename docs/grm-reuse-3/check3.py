"""Pilot-only prefix, visibility and label plumbing. No validation or terminal labels used."""
from base import *
def light():
 import selectstats as st
 from analysis_scores import truth,compare
 from settings import pairs
 v=load(path('generic-private','pilot'));p=load(path('generic-public','pilot'))
 assert truth(p,v,False).shape==(96,8,7)
 for r in 'RIM':
  for m in PREFIX:
   z=compare(p,m,r,v['formula'])
   assert not np.any(z[0])if m==1 else z[0].any()
 # A single unresolved trial must move only its appropriate endpoint.
 shape=(4,32,1,4,4)
 d=dict(layer=np.tile(np.arange(4).repeat(8),(4,1)),sub=np.tile(np.repeat([0,1,2,3,4,5],[8,4,4,4,4,8]),(4,1)),env=np.arange(4),seed=[9461],data=np.zeros(shape,'i4'))
 d['data'][1,13,0,3,3]=1
 a=st.aggregate(d)['effects'][0]
 assert a['unknown']==1 and a['upper']==1.5625 and a['lower']==0 and a['low']==0
 put('unit.json',dict(checked=96,queries=96*8,lengths=PREFIX,unresolved=a))
 print(a)
def check():
 from inference import setup,controls,adapter,encoder,exam_inputs,infer_generic,MODES,DEV,torch,gpu
 setup();p=load(path('generic-public','pilot'))
 ms={arm+'0':encoder('pilot',0,arm).eval()for arm in 'FG'}
 start=time.monotonic();rows=[]
 for m in PREFIX:
  out={}
  for mode in MODES:
   data=exam_inputs(p,m,mode)
   if len(mode)==2 or mode=='R':assert (data['parent']==-1).all()
   else:
    ii,jj=np.where(data['parent']>=0)
    assert (data['parent'][ii,jj]<m).all()
    assert np.all((data['x'][ii,jj]!=data['x'][ii,data['parent'][ii,jj]]).sum(-1)==1)
   z=infer_generic(data,ms);assert z['prob'].shape==(2,96,8,2,3)
   assert np.allclose(z['prob'].sum(-1),1.,atol=1.e-6)
   assert z['cmp'].shape==(2,96,16,5)
   out[mode]=z['prob'];rows.append(dict(n=96,m=m,mode=mode,seconds=z['seconds'].sum()))
   if m<128:
    copy={k:y.copy()for k,y in p.items()}
    for field in ['x','y','parent','col']:copy[mode[0]+field][:,m:]=-7
    altered=exam_inputs(copy,m,mode)
    assert all(np.array_equal(data[k],altered[k])for k in data)
  if m==1:assert all(np.array_equal(out[h],out[h+'0'])for h in 'IM')
  progress('pilot-prefix',PREFIX.index(m)+1,len(PREFIX),start)
 table('pilot-prefixes',rows)
 put('visibility.json',dict(checks={k:controls(v,adapter(0))for k,v in ms.items()},gpu=gpu(),seconds=time.monotonic()-start))
 print(now(),time.monotonic()-start)
if __name__=='__main__':
 with job('contract-tests-'+sys.argv[1]):(light if sys.argv[1]=='public'else check)()
