from train5 import *
def verify():
 assert fh('plan.json')=='84100b2cb4176a1e255f9c1222831b50bb735a9ef0f72161d236fbbf80338131'
 plan=read('plan.json');assert all(fh(k)==h for k,h in plan['inputs'].items())
 locks={};training=[];courses=[];resume=[]
 for arm in ARMS:
  root=OUT/'train'/arm
  end=read(root/'end.json')
  assert all(fh(root/(k+'.pt'))==h for k,h in end['weights'].items())
  locks[arm]=dict(hash=fh(root/'end.json'),final=end['final'],levels=end['stages'])
  j=0 if arm[0]!='N'else 1
  hist=read(OUT/'train'/end['bound']/'log.gz')
  assert len(hist)*256==end['steps']
  for r in hist:
   b=r['block'][j];check=r['check']
   training.append(dict(arm=arm,level=r['level'],**b,gate_owner=end['bound'],dev=check['rate']if not j else None,min_class=min(check['partial'])if not j else None,forget_min=min(r['prev'])if r['prev']and not j else None))
  for z in end['stages']:
   courses.append(dict(arm=arm,bound=end['bound'],level=z['level'],step=z['steps'],result=z['result']if not j else 'tied',gate=z['rate']if not j else None))
  # Cold replay an entire 256-step block to a preexisting commitment (includes mixed on-policy updates).
  for l,u in [(0,0),(0,256)]:
   net,opt,ck=restore((root/(label(l,u)+'.pt')).read_bytes())
   data,n=bank5(l,net)
   row=hist[u//256];args=row['block'][j]
   new=block(net,opt,data,l,u,u+256,n,row['review'],args['ratio'],24)
   assert new['stream']==args['stream']and digest(net)==row['finger'][arm]
   assert ck['level']==l and ck['step']==u and ck['meta']['review']==row['review']
   resume.append(dict(arm=arm,level=l,restore=u,end=u+256,stream=new['stream'],digest=digest(net),identical=True))
  print(now(),arm,end['final'],flush=True)
 tab('learning',training);tab('stages',courses);tab('resume',resume)
 put('weights.json',dict(at=now(),locks=locks,plan=fh('plan.json'),parent=FROZEN))
 state('blind-ready',n=len(training)*256*24,eta=0,resume='weights.json')
if __name__=='__main__':
 with job('training-freeze'):verify()
