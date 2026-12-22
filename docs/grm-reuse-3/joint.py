"""Isolated, paired cost probes on pilot inputs only. No test data, no tuning on results."""
from base import *
def test_cpu(index):
 from answer import entries,evaluate
 c=names('pilot')[1];items=entries('pilot',c)
 a=[(name+str(j),j,u,v,h)for j in range(3)for name,_,u,v,h in items]
 orig=load(path('pred/pilot',c));z=evaluate('pilot',c,a)
 put(TMP/('ready-%d.flag'%index),b'1')
 limit=time.monotonic()+100
 while not (TMP/'ready-gpu.flag').exists():
  assert time.monotonic()<limit;time.sleep(.15)
 begin=time.monotonic()
 out=[]
 for turn in range(3):
  z=evaluate('pilot',c,a,rev=turn%2)
  assert all(np.array_equal(z[k][:,:4],orig[k])for k in ['ids','owner','short','ordered','rank'])
  out.append(round(float(z['wall']),4))
 return dict(start=begin,index=index,times=out,seconds=time.monotonic()-begin,peak=safety()['peak'],cost=np.mean(z['timing'],0).tolist(),samples=len(z['id'])*len(out))
def cpu():
 import concurrent.futures as f
 t=time.monotonic()
 with f.ProcessPoolExecutor(4)as pool:stats=list(pool.map(test_cpu,range(4)))
 latest=max(i['start']+i['seconds']for i in stats)
 d=latest-min(i['start']for i in stats)
 row=dict(work=stats,total=time.monotonic()-t,warm_wall=d,qps=sum(q['samples']for q in stats)/d)
 put('cpu-shared.json',row);print(now(),row['qps'],d,row['total'])
def gpu_check():
 from pretrain import setup,reset,optimizer,sync,data,batch,read,ckpt,gpu
 setup();model=reset(0);opt=optimizer(model)
 state=read(ckpt('pre','pilot',0,'G',4));model.load_state_dict(state['net']);opt.load_state_dict(state['optimizer'])
 b=list(data('pilot',0,'G',4));sync()
 limit=time.monotonic()+100
 while not all((TMP/('ready-%d.flag'%i)).exists()for i in range(4)):
  assert time.monotonic()<limit;time.sleep(.15)
 put(TMP/'ready-gpu.flag',b'1');t=sync()
 laps=[]
 for j in range(10):
  st=sync()
  for i,v in enumerate(b):batch(model,opt,v,32+i,64)
  laps.append(sync()-st)
 z=dict(start=t,seconds=sync()-t,passes=laps,steps=80,meta=gpu())
 put('gpu-shared.json',z);print(now(),z)
if __name__=='__main__':
 with job('joint-'+sys.argv[1]):(gpu_check if sys.argv[1]=='gpu'else cpu)()
