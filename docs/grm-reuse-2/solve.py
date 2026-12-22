"""Public forward pass. No generator, origin, private scoring or future observation interface."""
from learn import *
def run(x,y,net,keys,models,k,reverse=False,dev=False):
 start=time.perf_counter_ns();mem=memory(net)
 tags=list(models)
 methods=['B','H']+([v for v in tags]if dev else [a for v in tags for a in ([v]if v[0]=='D'else [v,'R'+v[1:]])])
 # Column names accompany every answer. No assumed order is used in evaluation.
 n=len(x);z=trace(n,len(methods),k);z['arms']=np.array(methods)
 z['short']=np.empty((n,4,80),'i4')
 z['length']=np.empty((n,4),'i4')
 z['bids']=np.zeros((n,len(tags),154),'f8');z['tags']=np.array(tags)
 z['cost']=np.zeros((n,6),'i8');z['timing']=np.zeros((n,len(methods),2),'i8')
 for i in (reversed(range(n))if reverse else range(n)):
  c=static(net,mem,keys,x[i],y[i])
  z['short'][i]=c['q'];z['length'][i]=c['n']
  tick=time.perf_counter_ns();frames={'E':describe(c,3),'D':describe(c,2)}
  z['cost'][i,:5]=c['costs']+[time.perf_counter_ns()-tick]
  for m,arm in enumerate(methods):
   t=time.perf_counter_ns()
   if m<2:q,p=c['q'],EMPTY
   elif arm[0]!='R':
    frame=frames[arm[0]];data,(lanes,loc,_)=frame
    vals=bids(data,models[arm])
    z['bids'][i,tags.index(arm),:len(vals)]=vals
    rawp=np.zeros((3,80));rawp[lanes,loc]=vals
    idx=np.argsort(-rawp,axis=1,kind='stable');idx[0]=np.arange(80)
    row=np.arange(3)[:,None];q=c['q'][row,idx];p=rawp[row,idx]
   else:
    # Identical ranking to the paired E. R never reads numeric bids in the kernel.
    assert methods[m-1]=='E'+arm[1:]
   t2=time.perf_counter_ns()
   r=act(c,ARMS.index(arm[0]),q,p,z,i,m)
   z['timing'][i,m]=[t2-t,time.perf_counter_ns()-t2]
   assert 0<=r<=k
  z['cost'][i,5]=time.perf_counter_ns()-tick
 z['wall']=np.array((time.perf_counter_ns()-start)/1e9)
 return z
def access(c):
 a=load(pp(c));f=path('model',c)
 assert block(f)['support']==fh(path('support',c))
 assert set(a)==({'x','y','nonce','id'}|({'pool'}if 'pool'in a else set()))
 return a,load(f)
def equivalent(original,cold):
 assert original.keys()==cold.keys()
 for k in original:
  if k not in ('cost','timing','wall','setup'):assert np.array_equal(original[k],cold[k]),k
def solve(c,models,k,out,reverse=False,dev=False):
 if not reverse and block(out):return
 p,net=access(c);t=time.perf_counter();key=ties(p);dt=time.perf_counter()-t
 z=run(p['x'],p['y'],net,key,models,k,reverse,dev)
 z['id']=p['id'];z['setup']=np.array(dt)
 if reverse:equivalent(load(out),z)
 else:save(out,z,inputs=[fh(pp(c)),fh(path('model',c))])
def locked(ns=7):
 freeze=codecheck('freeze')
 for k,h in freeze['trees'].items():assert h==fh(path('trees/train',k))
 return weights('train',freeze['selected'],ns)
def main(label,first,step,mode):
 codecheck('plan');dev=label=='dev'
 if dev:
  trees={m+'-'+str(n):v for n in NODES for m,v in weights('train',dict(D=n,E=n),7).items()}
 else:trees=locked()
 sub=names(label)[first::step];cold=mode=='cold';t=time.monotonic()
 if cold:sub=sub[::-1]
 log={};tag=f'{label}-{mode}-{first}'
 manifest=codecheck('delivered'if not dev else 'development')
 for i,c in enumerate(sub):
  dest=path('pred/'+label,c)
  assert manifest['bound'][c]==[fh(pp(c)),fh(path('model',c))]
  if cold:assert js(X/'submission.json')['main'][c]==fh(dest)
  solve(c,trees,32 if dev else 128,dest,cold,dev)
  log[c]=fh(dest)
  progress(tag,i+1,len(sub),t,'solve.py '+' '.join(sys.argv[1:]))
  if mode=='checkpoint'and i==0:return
 put(tag+'.json',dict(scores=log,bound=fh(X/('development.json'if dev else 'delivered.json'))))
if __name__=='__main__':
 label,first,step,mode=sys.argv[1:]
 with job('-'.join(sys.argv[1:])):main(label,int(first),int(step),mode)
