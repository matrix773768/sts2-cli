"""Recompute the main statistic directly from second-reader receipts and the pre-battle predictions."""
from db import *
def main():
 hold=lock('holdout');pred=lock('predictions');refs=lock('admit')['items']
 assert pred['at']<next(z['start']['at']for z in log('jobs')if z['job'].startswith('drun-menu')and 'start'in z)
 assert hold['at']<=lock('allocated')['at']<=lock('admit')['at']<=pred['at']
 names=['X','X+O_8','X+S_8','X+H0_8','X+T_8','X+Sstar_8','parent-X','parent-Phi','parent-M','early-X','early-M']
 en={(v[0],v[2],v[3]):v[4]for v in read(X/'menu-evidence.gz')};gr={v[0]:v for v in read(X/'growth-evidence.gz')}
 allg=defaultdict(list);cost=Counter();err=defaultdict(list);seen=set();requests=set();pairs=Counter();starts=[]
 for part in pred['batches']:
  chunk=unbind(part['ref']);k=part['k'];offset=352 if k=='growth'else 0
  for row,i in enumerate(chunk['slots']):
   h=refs[i+offset];a=unbind(h);plan=unbind(a['plan']);s=plan['summary']['source']
   assert s['seed']==hold['order'][i+offset] and s['seed']not in seen;seen.add(s['seed'])
   y={};proof=read(U/f'proof/{k}/{i:05d}.gz');request_rows=unbind(proof['ref'])['rows']
   assert proof['plan']==a['plan']['hash']
   entries={(w[0],w[1],w[2]):w for w in a['receipts']}
   for rec,r in zip(proof['receipts'],request_rows,strict=True):
    assert r['req']not in requests;requests.add(r['req'])
    early=entries[rec[0],r['initial'],r['board']];win,hp,spent=rec[2]
    assert win==(hp>0) and rec[1]==r['boundary']
    starting=early[5 if early[4]=='actual'else 6];assert starting==r['hp'] and starting-hp==r['net']
    if starting!=r['opening']:starts.append(dict(k=k,slot=i,g=r['g'],key=r['k'],action='/'.join(r['n']),enc=early[3],resource=early[4],entry=starting,opening=r['opening'],end=hp,change=r['opening']-starting))
    for b in r['n']:
     kk=(r['g'],r['k'],b);assert kk not in y
     y[kk]=None if early[4]=='full'and spent else starting-hp
    cost.update({k+'CPU':r['cpu'],k+'Physical':1})
   if k=='menu':
    good=0
    for model in names:
     p=chunk['arms'][model]['net'][row];e=[]
     for j in range(4):
      truth=[y[0,j,str(b)]for b in range(4)]
      if model in ('X','X+O_8','X+S_8','X+H0_8'):assert truth==en[s['seed'],j,model]
      if None in truth:continue
      e.append(sum(abs((p[j][l]-truth[l])-(p[j][-1]-truth[-1]))for l in range(3))/3)
     if e:err[model].append(sum(e)/len(e))
     good=len(e)
    pairs[good]+=1
   else:
    t=s['take'];r=gr[s['seed']];assert t==r[2] and r[3]==len(set(map(tuple,s['suffixes'])))
    for g in range(4):
     for j in range(2):
      values=[y[g,j,'S'+m]-y[g,j,'A'+m]for m in ['0','h','r']]
      assert values==r[4][2*g+j]
    for model in names:
     p=chunk['arms'][model]['growth'][row][t];delta=sum(x[1]-x[0]for x in r[4])/8
     allg[model].append(abs(p-delta))
 scores={r['model']:float(r['mae'])for r in readtab('independent')}
 growth={r['model']:float(r['mae'])for r in readtab('growth')if r['target']=='growth'}
 out=[]
 for name in names:
  x=np.mean(err[name]);g=np.mean(allg[name])
  assert abs(scores[name]-x)<1e-11 and abs(growth[name]-g)<1e-11
  out.append(dict(model=name,n=len(err[name]),mae=x,delta=x-scores[name],growth=g,gdelta=g-growth[name]))
 tab('entry-effects',starts);tab('recount',out);tag('rawcheck',dict(verified=now(),worlds=len(seen),unique=len(requests),cost=cost,complete={str(k):v for k,v in pairs.items()}));print(lock('rawcheck'))
if __name__=='__main__':
 with job():main()
