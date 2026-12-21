from domain import *
# No model or prediction imports. Read the Rust event records and check the balances against the underlying state.
def oracle_native(tree,cmd):
 if len(tree)!=2:return dict(status='unresolved_legal')
 a,z=tree;h=a[4];b=a[2];m=a[5];power=a[6:10];ash=cmd[1]>=2
 assert a[18]&1 and a[3:6]==cmd[4:7] and power==cmd[7:11]
 led=[];resp=[];mask=0;end=lastburn=lastgain=None
 hits=grants=raw=powered=0
 cut=z.index(-401,23)
 splits={z[j]:z[j+2:j+4]for j in range(cut+4,len(z),4)}
 for i,(pos,k,obj,n)in enumerate(stream(tree)):
  src=1;par=0;target=mod=0
  if k==4:
   assert i==0;t=BEGIN;n=a[3]-z[3];par=-1
  elif k==5:t=END;end=i
  elif k==1:
   t=BURN;target=obj;par=end if obj==1 else 0;lastburn=i
   assert par is not None and not(mask&(1<<(obj-1)));mask|=1<<(obj-1)
  elif k==3:
   grants+=1
   if led[-1][0]==BURN and power[2]:
    t=GAIN;src=22;par=lastburn;assert n==power[2];resp.append([par,src,2]);lastgain=i
   else:
    t=WARD
    if power[1]:mod=21;resp.append([i,mod,1])
   b+=n
  elif k==2:
   target=1;hits+=1;raw+=n
   assert splits[pos]==[max(0,n-m),min(n,m)]
   if led[-1][0]==GAIN and power[3]:
    assert n==power[3];t=SHOT;src=24;par=lastgain;resp.append([par,src,3])
   elif ash and led[-1][0]in (GAIN,BURN):
    assert n==3;t=SHOT;src=23;par=lastburn;resp.append([par,src,3])
   else:
    t=HIT;powered+=1
    if power[0]:mod=20;resp.append([i,mod,1])
   h=max(0,h-max(0,n-m));m=max(0,m-n)
  else:raise AssertionError(k)
  led.append([t,src,0,target,n,par,mod,z[3],b,h,m,73,mask,0])
 assert z[1:6]==[73,b,z[3],h,m] and mask==z[22]and z[11]==mask.bit_count()
 assert [raw,hits,grants]==z[15:18] and z[19]==int(h==0)and end!=None
 assert z[12]==a[12]-1+8-z[13]-(mask>>1).bit_count()
 return dict(events=led,resp=resp,net=[a[4]-h,b-a[2]],tail=[8-z[13],z[14],z[19]],status='ok')
def oracle_synth(s):
 # Closed schedule rather than recursive queue. The enemy relay can address the player.
 u={v.slot:v for v in s.units};rank={v.slot:i for i,v in enumerate(sorted(s.units,key=lambda v:v.order))}
 a,d,p=u[31],u[32],u.get(33)
 led=[];resp=[];vals=[s.energy-1,s.block,s.hp,s.shield,73,0,0]
 def append(t,source,owner,target,n,parent):
  led.append([t,source,owner,target,n,parent,0,*vals]);return len(led)-1
 def fire(v,i):
  r=v.grammar[5]+4*v.grammar[-1]
  resp.append([i,v.slot,r])
  if r>4:vals[-1]|=1<<rank[v.slot]
 append(BEGIN,1,0,0,1,-1)
 for j in range(2):
  if not vals[2]:break
  i=append(PULSE,1,0,0,1,0)
  if a.active and (not j or not a.grammar[-1]):
   fire(a,i);k=append(ECHO,31,a.owner,a.owner,1,i)
   if d.active and (not j or not d.grammar[-1]):
    fire(d,k);q=d.owner
    if d.grammar[5]==FIRE:
     armor=1 if q else 3;hp=4 if q else 2
     through=max(0,d.level-vals[armor]);vals[armor]+=through-d.level;vals[hp]=max(0,vals[hp]-through)
     append(SHOT,32,q,1-q,d.level,k)
    else:vals[1+2*q]+=d.level;append(GAIN,32,q,q,d.level,k)
  if vals[2]and p and p.active:
   fire(p,i);vals[1]+=p.level;append(GAIN,33,0,0,p.level,i)
 append(END,1,0,0,0,0)
 return dict(events=led,resp=resp,net=[s.hp-vals[2],vals[1]-s.block],tail=[0,int(vals[2]>0),int(not vals[2])],status='ok')
def score(p,t):
 return all(p[k]==v for k,v in t.items())and t['status']=='ok'
def labels(pairs,cmds,reverse=False):
 if not cmds:return [],[[oracle_synth(s)for s in pair]for pair in pairs]
 lines=native(cmds[::-1],0)[::-1]if reverse else native(cmds)
 y=[oracle_native(row,c)for row,c in zip(lines,cmds)]
 return lines,[y[i:i+2]for i in range(0,len(y),2)]
