"""Post-freeze measurement readout. Scores and enemy-specific diagnostics are distinct."""
from brstats import *
from brfeatures import fingerprint,battle
from brpolicy import Player,forward,probability
from brlabels import physical,growth
from brpanel import context
from brdata import sourcebank
def fit_seen():
 p=U/'seen.gz'
 if p.exists():return set(read(p))
 ids=set()
 for k in ['fit','discovery','development']:
  for i,x in sourcebank(k):
   v=x['view'];ids.update(fingerprint(z)for z in [v['pre'],*v['states']])
 for i in range(512):
  z=read(U/f'tasks/fitGrowth/{i:05d}.gz');v=z['summary']['view']
  ids.update(fingerprint(s)for s in [v['pre'],*v['states']])
 put(p,sorted(ids));return ids
def predictions(player,v,targets):
 ans={};mask=[]
 for a in ARMS[1:]:
  x,_=player.encode([v],a,cache=False)
  y=np.array([battle(t)for t in targets])[None]
  hs=[];aux=[]
  for z in player.owner[a]:
   h,w=forward(x,z,y);hs.append(h[0]);aux.append(w[0])
  h=np.stack(hs);w=np.stack(aux)
  scores=probability(h[...,0]).mean(0);d=h.mean(0)
  m,s,g,r=player.stats
  ans[a]=dict(loss=w[:,:,:,0].mean(0)*s+m,death=probability(w[:,:,:,1]).mean(0),choose=int(scores.argmax()),scores=scores,potential=(d[:,1]-d[3,1])*g,endpoint=(d[:,2]-d[3,2])*r)
 return ans
def bind_one(z,a,v,ans):
 r=a['summary']['source'];assert sig(v)==z['public']and z['query']==r['query']and z['seed']==r['seed']and z['base']==r['base']
 for arm,data in ans.items():
  assert z['picks'][arm]==data['choose'];np.testing.assert_allclose(z['scores'][arm]['scores'],data['scores'],atol=1e-9,rtol=0)
 return z['picks']
def grouping(input_rows,keys,fields):
 out=[]
 for k,rr in roll(input_rows,keys).items():
  for z in group_ci(rr,k,fields):out.append(dict(zip(keys,k),cells=len(rr),**z))
 return out
def metrics(rows):
 rs=[v for v in rows if v['death']is not None]
 return grouping(rs,['arm','room','hp'],['lossMAE','deathBrier','lossBias','deathBias'])
def single_eval(k,save=True):
 import bv
 p=Player('fit');seen=fit_seen()
 picks=unbind(lock('actions-'+k)['picks']);detail=[];dec=[];pairs=[];blocked=[];actual=[]
 t0=time.monotonic()
 for i,ref in enumerate(picks):
  z=unbind(ref);a,ys=physical(k,i);r=a['summary']['source'];v=context(r)
  assert v==a['summary']['view']
  fp=fingerprint(v['pre']);unseen=int(fp not in seen)
  base=dict(world=z['seed'],index=i,act=v['pre']['act'],unseen=unseen,build=fp)
  if not a['groups']:
   assert z['blocked']==a['blocked'];blocked.append(dict(base,reason=z['blocked']));continue
  ts=a['groups'][0]['targets'];ans=predictions(p,v,ts)
  choose=bind_one(z,a,v,ans)
  for j,target in enumerate(ts):
   group=dict(base,condition=j,room=target['room'],enc=target['enc'],hp=target['hp'])
   rawrows=[ys[0,j,str(x)]for x in range(4)]
   losses=[y['net']if not y['mask']else None for y in rawrows]
   dead=[int(not y['win'])if not y['mask']else None for y in rawrows]
   for idx,r0 in enumerate(rawrows):
    actual.append(dict(group,action=idx,net=losses[idx],death=dead[idx],mask=r0['mask'],request=r0['req']))
   for h,b in COMPARISONS:
    u,w=choose[h],choose[b]
    if losses[u]is not None and losses[w]is not None:
     dec.append(dict(group,comparison=h+'-'+b,armPick=u,refPick=w,changed=int(u!=w),lossGain=losses[w]-losses[u],deathGain=dead[w]-dead[u],saved=int(dead[w]>dead[u]),lost=int(dead[w]<dead[u]),tie=int(losses[u]==losses[w])))
   for arm,an in ans.items():
    l=an['loss'][j];d=an['death'][j]
    for idx,y in enumerate(losses):
     if y is None:continue
     measured=dead[idx]
     detail.append(dict(group,arm=arm,action=idx,loss=y,death=measured,lossPred=l[idx],deathPred=d[idx],lossMAE=abs(l[idx]-y),deathBrier=(d[idx]-measured)**2,lossBias=l[idx]-y,deathBias=d[idx]-measured))
    for u,w in itertools.combinations(range(4),2):
     if losses[u]is None or losses[w]is None:continue
     diff=losses[w]-losses[u];pred=l[w]-l[u]
     pairs.append(dict(group,arm=arm,type='vs_skip'if w==3 else 'take_vs_take',left=u,right=w,trueGain=diff,predGain=pred,mae=abs(pred-diff),tie=int(diff==0),survivalFlip=int(dead[w]!=dead[u]),wrongWay=int(pred*diff<0),correctNonTie=None if diff==0 else float(pred*diff>0)))
    if None not in losses:
     best=int(l.argmin());chosen=choose[arm]
     dec.append(dict(group,comparison=arm+'_enemy-'+arm,armPick=best,refPick=chosen,changed=int(best!=chosen),lossGain=losses[chosen]-losses[best],deathGain=dead[chosen]-dead[best],saved=int(dead[chosen]>dead[best]),lost=int(dead[chosen]<dead[best]),tie=int(losses[chosen]==losses[best]),oracleGap=losses[chosen]-min(losses)))
  if (i+1)%128==0:update('independent-menu',i+1,len(picks),t0)
 if save:
  for name,records in [('menu-score',detail),('menu-outcome',actual),('menu-pair',pairs),('menu-decision',dec)]:put(U/f'analysis/{name}.gz',records)
  tab('menu-masked',blocked or [dict(reason='none',n=0)])
  tab('strength',metrics(detail))
  tab('strength-all',grouping(detail,['arm','hp'],['lossMAE','deathBrier','lossBias','deathBias']))
  tab('strength-unseen',grouping(detail,['arm','unseen','hp'],['lossMAE','deathBrier']))
  tab('calibration',[dict(arm=a,protocol=h,**x)for (a,h),rr in roll(detail,['arm','hp']).items()for x in calibration(rr)])
  tab('pair-accuracy',grouping(pairs,['arm','type','hp'],['mae','tie','survivalFlip','wrongWay','correctNonTie']))
  tab('card-marginal',grouping(dec,['comparison','hp'],['lossGain','deathGain','changed','saved','lost','tie']))
  tab('card-enemy',grouping([r for r in dec if '_enemy'in r['comparison']],['comparison','room'],['lossGain','deathGain','oracleGap']))
  tab('card-unseen',grouping(dec,['comparison','hp','unseen'],['lossGain','deathGain']))
  tab('card-changed',grouping([v for v in dec if v['changed']],['comparison','hp'],['lossGain','deathGain']))
  put(X/'menu-denominator.json',dict(assigned=len(picks),blocked=len(blocked),tasks=len(actual),censored=sum(bool(x['mask'])for x in actual),fingerprints=len(set(z['build']for z in actual)),unseen=len(set(z['world']for z in actual if z['unseen'])),fit_seen=len(seen)))
 print(len(detail),len(dec),len(pairs),len(blocked),now())
def growth_eval():
 import bv
 p=Player('fit');seen=fit_seen()
 picks=unbind(lock('actions-growth')['picks']);data=[];paired0=[];raw0=[];turn=[];cost=[]
 t0=time.monotonic()
 for i,ref in enumerate(picks):
  z=unbind(ref);a,ys=physical('growthGrowth',i);r=a['summary']['source'];v=context(r);assert v==a['summary']['view']
  targets=a['groups'][0]['targets'];ans=predictions(p,v,targets)
  choice=bind_one(z,a,v,ans);s=r['seed']
  styles={x['name']:x for x in a['groups'][0]['styles']}
  for arm in ARMS:assert styles[arm]['base']['rp6']['items'][0]['pick']==choice[arm]
  event=dict(world=s,act=v['pre']['act'],index=i,take=r['take'],unseen=int(fingerprint(v['pre'])not in seen),distinct=r['distinct'])
  scores={};hp={};death={}
  for label in ['A0','S0','Ah','Sh','Ar','Sr',*ARMS]:
   samples=[ys[g,j,label]for g in range(4 if label not in ARMS else 1)for j in range(2)]
   assert all(not x['mask']for x in samples)
   scores[label]=-np.mean([x['net']for x in samples]);death[label]=np.mean([int(not x['win'])for x in samples])
  for u,y in ys.items():raw0.append(dict(world=s,g=u[0],key=u[1],label=u[2],net=y['net'],death=int(not y['win']),req=y['req']))
  def added(m):return len(styles[m]['state']['deck'])-len(v['pre']['deck'])
  for h,b in COMPARISONS:
   paired0.append(dict(event,comparison=h+'-'+b,room=targets[0]['room'],gain=scores[h]-scores[b],deathGain=death[b]-death[h],added=added(h)-added(b),length=len(r['suffixes'][0])+1))
  for arm in ARMS:
   turn.append(dict(event,arm=arm,loss=-scores[arm],death=death[arm],added=added(arm),length=len(r['suffixes'][0])+1))
  d0=scores['A0']-scores['S0'];dh=scores['Ah']-scores['Sh'];dg=dh-d0;dr=scores['Ar']-scores['Sr']-d0
  for arm,h in ans.items():
   pred=h['potential'][r['take']];e=h['endpoint'][r['take']]
   data.append(dict(event,arm=arm,current=d0,future=dh,improvement=dg,abstractPrediction=pred,endpoint=e,fourCell=dr,adaptiveMAE=abs(dg-pred),endpointMAE=abs(dh-e),conditionalMAE=abs(dr-pred),missingBaseline=abs(dg),zeroGain=abs(dg)-abs(dg-pred),agreementNonTie=None if dg==0 else int(pred*dg>0),opportunityAgreement=None if dr==0 else int(pred*dr>0)))
  if (i+1)%128==0:update('independent-growth',i+1,len(picks),t0)
 put(U/'analysis/growth-physical.gz',raw0)
 tab('growth-roots',data);tab('sequential-roots',turn)
 tab('sequential',grouping(turn,['arm'],['loss','death','added','length']))
 tab('sequential-pair',grouping(paired0,['comparison'],['gain','deathGain','added']))
 tab('sequential-unseen',grouping(paired0,['comparison','unseen'],['gain','deathGain']))
 tab('growth',grouping(data,['arm'],['current','future','improvement','fourCell','adaptiveMAE','endpointMAE','conditionalMAE','missingBaseline','zeroGain','agreementNonTie','opportunityAgreement']))
 correlations=[]
 for (arm,),rr in roll(data,['arm']).items():
  col=lambda f:[z[f]for z in rr]
  for u,w in [('abstractPrediction','improvement'),('abstractPrediction','fourCell'),('endpoint','future')]:
   x,y=np.array(col(u)),np.array(col(w));rs=rng(arm,u,w);c=[]
   for j in range(40):
    ids=rs.integers(len(rr),size=(250,len(rr)))
    xx,yy=x[ids],y[ids];xx-=xx.mean(1,keepdims=True);yy-=yy.mean(1,keepdims=True)
    c.extend((xx*yy).sum(1)/np.maximum(1e-12,np.linalg.norm(xx,axis=1)*np.linalg.norm(yy,axis=1)))
   correlations.append(dict(arm=arm,x=u,y=w,r=corr(y,x),lo=np.quantile(c,.025),hi=np.quantile(c,.975),n=len(x)))
 tab('growth-correlation',correlations);print(len(raw0),now())
if __name__=='__main__':
 with job():single_eval('menu')if sys.argv[1]=='menu'else growth_eval()
