"""Paired streams, single-arm stopping gates. This process cannot open the blind panels."""
from driver import *
def course(l,kind='train',limit=None):
 key=kind+str(l);assert kind in ('train','dev')and l in range(6)
 file=OUT/'curriculum'/(key+'.gz')
 assert fh(file)==read('split.json')[key]['file']
 return read(file)[:limit]
def bank5(l,net):
 rows=course(l);n=len(rows)
 if l:
  for a in range(l):rows+=course(a,limit=2048//l)
 data=Batch(rows);x=data.visible(list(range(net.m)),net.V)
 if net.a:
  pieces=[material(rows[j:j+1024])for j in range(0,len(rows),1024)]
  size=max(z.shape[1]for z in pieces)
  memo=np.concatenate([np.pad(z,((0,0),(0,size-z.shape[1]),(0,0)))for z in pieces])
 else:memo=None
 return (data,x,memo),n
def val(l,net,limit=None):
 data=Batch(course(l,'dev',limit))
 return data,data.visible(list(range(net.m)),net.V)
def examine(net,panel):
 out,s=evaluate(net,*panel)
 rate,by,seeds=accuracy(out,panel[0])
 return dict(rate=float(rate),partial=np.array(by).tolist(),seeds=seeds.tolist(),cost=float(out['cost'][:,:,0].mean()),secs=s['elapsed'])
def label(l,u):return f'L{l}/u{u:05d}'
def train(arm):
 plan=read('plan.json')
 assert all(fh(k)==h for k,h in plan['inputs'].items())
 path=OUT/'train'/arm;isD=arm[0]=='D'
 assert not (path/'end.json').exists()
 nets=[initnet(arm,IDS)]
 if isD:nets.append(initnet('N'+arm[1],IDS))
 mount={};cycles=[];latched=[];steps=0;states=[];adjust=.25
 for l in range(6):
  streak=0;peaks=[];levelt=time.time()
  bank,n=bank5(l,nets[0][0]);dev=val(l,nets[0][0])
  old=[val(j,nets[0][0],384) for j in range(l)]
  for net,opt in nets:
   f=OUT/'train'/net.arm/(label(l,0)+'.pt')
   if not f.exists():put(f,serialize(checkpoint(net,opt,l,0,dict(prev=latched,review=adjust))))
   mount[net.arm,label(l,0)]=fh(f)
  for u in range(0,8192,256):
   end=u+256;pos=(u//256)%4;ratio=[1.,.5,.2,0.][pos];name=label(l,end)
   part=path/(name+'.json')
   if part.exists():
    saved=read(part);nets=[restore((OUT/'train'/a/(name+'.pt')).read_bytes())[:2]for a in saved['names']]
    for net,_ in nets:assert saved['finger'][net.arm]==digest(net)
    assert saved['review']==adjust
   else:
    tick=time.perf_counter()
    rows=[]
    for net,opt in nets:
     r=block(net,opt,bank,l,u,end,n,adjust,ratio,24)
     rows.append(r)
    check=examine(nets[0][0],dev)
    older=[examine(nets[0][0],z)['rate']for z in old]if old else []
    saved=dict(names=[x.arm for x,_ in nets],finger={k.arm:digest(k)for k,_ in nets},level=l,u=end,review=adjust,block=rows,check=check,prev=older,peak=rss(),health=guard(),elapsed=time.perf_counter()-tick)
    for net,opt in nets:
     file=OUT/'train'/net.arm/(name+'.pt')
     if not file.exists():
      put(file,serialize(checkpoint(net,opt,l,end,dict(prev=latched,review=adjust,check=check,streak_before=streak,position=end*24))))
     else:assert digest(load(net.arm,file))==digest(net)
    put(part,saved)
   steps+=256
   for net,opt in nets:
    file=OUT/'train'/net.arm/(name+'.pt');mount[net.arm,name]=fh(file)
   check=saved['check'];older=saved['prev'];cycles.append(saved)
   bar=STANDARDS[l]
   pass_now=(bar is not None and check['rate']>=bar and min(check['partial'])>=bar-.02)
   streak=streak+1 if pass_now else 0
   if any(v-r>.01 for v,r in zip(latched,older)):adjust=.5
   elif older and all(v-r<=.005 for v,r in zip(latched,older)):adjust=.25
   statefile=f'state/{arm}-{l}-{end}.json'
   if not Path(statefile).exists():
    put(statefile,dict(phase='training',arm=arm,course=l,updates=steps,samples=steps*24,rate=256/saved['elapsed'],remaining_s=(8192-end)*saved['elapsed']/256,health=saved['health'],issue=None,resume=name,dev=check['rate'],min_class=min(check['partial']),review_next=adjust))
   print(now(),arm,l,end,round(check['rate'],5),round(min(check['partial']),5),round(saved['elapsed'],2),flush=True)
   if pos==3:
    peaks.append(check['rate'])
    if streak>=2 or (l<5 and len(peaks)>=3 and max(peaks[-2:])<=max(peaks[:-2])+.0005):break
  latched.append(check['rate'])
  result='pass'if streak>=2 else 'complete'if l==5 else 'cap'if end==8192 else 'plateau'
  states.append(dict(arm=arm,level=l,steps=end,result=result,rate=check['rate'],streak=streak))
  if result!='pass':break
 for net,opt in nets:
  home=OUT/'train'/net.arm
  out=dict(arm=net.arm,bound=arm,seeds=IDS,steps=steps,stages=states,final=name,weights={z:h for (k,z),h in mount.items()if k==net.arm})
  put(home/'end.json',out)
 put(path/'log.gz',cycles)
 state('trained-'+arm,l,steps,steps*24,steps/sum(z['elapsed']for z in cycles),0,name,result=result,peak=rss())
if __name__=='__main__':
 with job('train-'+sys.argv[1]):train(sys.argv[1])
