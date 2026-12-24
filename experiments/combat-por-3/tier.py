"""Sizing uses only read-only development evidence + a current resource probe."""
from panel import *
from work import donor
def choose(nominations):
 by={a['arm']:a for a in nominations}
 assert len(by)==9 and all(v['n']==128 for v in by.values())
 ok=[v for k,v in by.items()if k[0]=='A'and v['hpD']>=-.25 and v['winD']>=-.005 and not v['missing']]
 pick=min(ok,key=lambda a:(a['meanCPU'],-int(a['arm'][1:])))['arm']if ok else 'A48'
 direct='W'+pick[1:];target=by[pick]['meanCPU']
 nearest=min((k for k in by if k.startswith('W')),key=lambda k:(abs(by[k]['meanCPU']/target-1),-int(k[1:])))
 ratio=target/by[direct]['meanCPU']
 timearm=direct if .9<=ratio<=1.1 else nearest
 keys=list(dict.fromkeys(['P',direct,pick,timearm]))
 return dict(nominated=bool(ok),qualify=[q['arm']for q in ok],A=pick,W=direct,Wtime=timearm,keys=keys,
  devRatio=target/by[timearm]['meanCPU'],eligible='safety and no missing, ancestor mean HP >= -0.25 and win >= -0.005; min mean CPU then larger b; absent use A48 diagnostic. Only nominated arm can enter large battle study')
def plan():
 nominees=read(Q/'nominations.json');assert nominees==summarize(128)
 result=choose(nominees);keys=result['keys']
 prof=read(Q/'test/pairs/result.json');d=prof['records']
 rootbytes=fmean(v['natural']for v in d if v['role']=='P')
 bothbytes=fmean(v['natural']for v in d)
 hist=read(Q/'runs/dev/done.json');reader=read(Q/'review/dev/done.json')
 blocks=[read(Q/'runs/dev/blocks'/f'{i}.json')for i in range(hist['blocks'])]
 bs=[v for v in blocks if v['arm']in keys]
 # Include real timing for the entire block and the independently charged receipt reader.
 battle=sum(v['bytes']for v in bs)/96
 root=fmean(v['recovered']for v in d)*len(keys)
 audit=sum(v['bytes']for v in reader['blocks'])/hist['bytes']
 natsec=prof['seconds']/16;fs=sum(v['duration']for v in bs)/96;rs=fs*1.55*len(d)/sum(v['encounters']for v in d)
 avail=check()['free'];levels=[]
 for tier,n in [('L+',1536),('L',768),('M',384),('S',128)]:
  m=n if result['nominated']else min(n,128)
  expected=round(n*(rootbytes+root)+m*(bothbytes+battle))
  receipt=math.ceil(audit*(n*root+m*battle))
  fsalloc=8192*(n+m)*(1+len(keys)) # row and tail rounding
  reserve=math.ceil(1.22*(expected+receipt+fsalloc))+230000000+160000000
  estimate=(natsec*(n+m)+fs*m+rs*n)*(1+reader['seconds']/hist['seconds'])+310
  levels.append(dict(tier=tier,roots=n,fights=m,assets=expected,tables=receipt,alloc=fsalloc,peak=reserve,
    finishLow=avail-reserve,ok=avail-reserve>=100230000000,sec=round(estimate)))
 chosen=next((v for v in levels if v['ok']),None)
 return dict(result=result,levels=levels,selected=chosen,free=avail,measured=dict(perRootSource=rootbytes,perFightSource=bothbytes,
   allBattles=battle,allRoots=root,readFactor=audit,donorS=natsec,fightS=fs,rootS=rs),at=now())
def run():
 s=plan();print(s);put(Q/'forecast.json',s)
