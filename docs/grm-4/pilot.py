from learn import *
from play import *
from truth import *
def teacher(v,arg):
 return teach(v.grammar,(-1,0,0,1,1,arg)if type(arg)==int else (arg[0],arg[1],int(v.owner!=arg[2]),v.active,v.charges,0))
class Single:
 def act(self,g,n):return teach(g,(-1,0,0,1,1,n))
 def respond(self,g,*args):return teach(g,(*args,0))
def peak():
 # PROCESS_MEMORY_COUNTERS
 a=(ctypes.c_ulonglong*12)();a[0]=80
 assert ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),a,80)
 return a[1]
def tests(api):
 s=synth(0,9,True)[1]
 no=replace(s,units=tuple(v.update(active=0)if v.slot==32 else v for v in s.units))
 off=replace(no,units=tuple(v.update(active=0)if v.slot==31 else v for v in no.units))
 l,h=[rollout(x,api)for x in (off,no)]
 assert l['net']==h['net']and l['events']!=h['events']
 assert not score(l,oracle_synth(no))and score(h,oracle_synth(no))
 assert rollout(replace(s,energy=0),api)['status']=='NA'
 assert rollout(replace(s,skills=4),api)['status']=='range'
 for a,status in [(np.array([0.,0.]),'zero_mass'),(np.array([float('nan')]),'nonfinite')]:
  try:mass(a);raise AssertionError
  except Failure as e:assert str(e)==status
 assert s.units[0].act(api,0)==None
 bad=replace(s,units=(*s.units,observer(77,ECHO,RELAY,1)))
 assert rollout(bad,api)['status']=='loop'
 return [l,h]
def exact_demo():
 # two independent uncertain discrete facts, each kept fixed on all occurrences on both sides
 pair=synth(0,9,True)
 class Test:
  def __getitem__(self,key):
   g,t,ph,rel,live,left,n=key;r=teach(g,(t,ph,rel,live,left,n))
   p=np.zeros((1,20 if t==-1 else 9));p[0,r]=1
   if r in (RELAY,ARM)and t>=0:p[0,r]=.75;p[0,0]=.25
   return p
 class C:prob=Test()
 result=bounded(pair,API(C(),0),100,0.)
 assert result['valid']==1 and result['leaves']==3 and result['unexpanded']==0
 return result
def pilot():
 assert len(PRIMARY)==32 and not set(PRIMARY)&oldpairs()
 put('support.json',dict(primary=PRIMARY,extra=EXTRA,engineering=PILOT,past=sorted(oldpairs()),synthetic='bits of 0:64, distinct relay and learner enemy'))
 tab('pilot-controls',[dict(name='exact',**exact_demo())])
 put('same-net.json',tests(Single()))
 perf=[]
 for b in range(3):
  r={};n=48
  def timed(k,fn,qty):
   t=time.perf_counter();ret=fn();r[k]=round(qty/(time.perf_counter()-t),2);return ret
  xy=timed('anonymous_s',lambda:dataset(16384,b+83700),16384)
  timed('encode_s',lambda:features(xy),len(xy))
  panels=[panel(g,c,n,True)for g,c in PILOT+[('Y',x)for x in (0,5,8)]]
  pairs=sum([p for p,_ in panels],[]);cmd=sum([c for _,c in panels],[])
  native_t=timed('native_s',lambda:native(cmd),len(cmd))
  y=[oracle_native(t,c)for t,c in zip(native_t,cmd)]+[oracle_synth(s)for p in pairs[len(cmd)//2:]for s in p]
  ss=sum(pairs,[])
  for i,(s,t)in enumerate(zip(ss,y)):
   h=rollout(s,Single());assert score(h,t),(i,h,t)
  model=Frozen(True);timed('cache_s',lambda:model.prepare(ss),len(ss))
  zz=timed('side_s',lambda:[rollout(s,a)for s in ss for a in model.apis],len(ss)*7)
  r['casts']=sum(len(z['casts'])for z in zz);r['outcomes']=Counter(z['status']for z in zz)
  timed('bounded_s',lambda:[bounded(p,model.apis[0],3)for p in pairs[::15]],len(pairs[::15]))
  def verify():
   m=Frozen(True,True);m.prepare(ss[::-1]);assert m.best==model.best
   assert native(cmd[::-1],0)[::-1]==native_t
   assert all(rollout(s,a)==zz[i*7+j] for i,s in enumerate(ss)for j,a in enumerate(m.apis))
  timed('verify_s',verify,len(ss)*7)
  r.update(peak=peak(),**guard(gpu=True));print(b,r,flush=True);perf.append(r)
 put('pilot.json',perf)
if __name__=='__main__':
 with job('pilot-verify'):pilot()
