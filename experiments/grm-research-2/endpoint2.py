"""Secondary accounting of the one natural comparison. No reranking or model selection."""
from base2 import *
from readout2 import ci
def study():
 name='confirm';c=lock(name);z=readtab('worlds-'+name)
 assert len(z)==c['n'] and read(X/'audit-confirm.json')['table']==fh(X/'tables/worlds-confirm.csv')
 g=defaultdict(list);info=[];unknown=[];known=0
 costs=Counter();net=0
 for i,v in enumerate(z):
  if i%384==0:guard()
  s=int(v['seed']);m=int(v['changed']);l=v['clear2L'];r=v['clear2C']
  if '?'in (l,r):unknown.append(v)
  else:known+=1;net+=int(r)-int(l)
  if not m:
   key='technical'if 'NativeFailure'in [v['statusL'],v['statusC']]else 'same'
   assert key=='technical'or l==r
  else:
   p=U/f'race/{name}/{s}-R.gz';assert fh(p)==v['hashC']
   a=read(p);assert a['model']==fh(X/'confirm.json')
   ms=[q for q in a['model_requests']if q['kind']=='card'and q['choice']!=q['base']]
   assert len(ms)==m and ms[0]['step']==int(v['first']) and all(u['reason']=='candidate'for u in ms)
   post={q['step']:q['after']for q in a['query']};assert not any(post[u['step']]for u in ms)
   x=next(x for x in a['world']['rows']if x['step']==ms[0]['step'])
   p=x['ov_pre'];opts=[k['projection']['deck'][-1]for k in x['ov']['candidates'][:3]]
   names=[t['kind']+'+'*t['level']for t in opts]+['~']
   y=names[x['action']];b=names[x['ov']['base']]
   key='to_Tremble'if y.rstrip('+')=='Tremble'else 'other'
   info.append(dict(seed=s,step=x['step'],changes=m,act=p['act'],floor=p['floor'],base=b,new=y,group=key,menu='|'.join(names),L=l,C=r))
   g['act'+str(p['act'])].append(v)
  g[key].append(v)
 assert len(g['same'])+len(g['technical'])+len(info)==len(z)
 assert sum(int(v['C'])-int(v['L'])for v in info if '?'not in [v['L'],v['C']])==net
 assert net==read(X/'confirm-summary.json')['clear2']['net']
 tab('first-confirm',info)
 out=[]
 for k,vs in g.items():
  if not vs:continue
  f=lambda x:int(x)if x!='?'else x
  d=ci([f(v['clear2L'])for v in vs],[f(v['clear2C'])for v in vs],'desc-'+k)
  out.append(dict(group=k,rows=len(vs),contribution=d.get('net',0)/known,**d))
 tab('subsets-confirm',out)
 counts=Counter((v['statusL'],v['statusC'])for v in z)
 result=dict(changed=len(info),modifications=sum(x['changes']for x in info),unresolved=len(unknown),net=net,
  status={'/'.join(k):v for k,v in counts.items()},first=fh(X/'tables/first-confirm.csv'))
 put(X/'exposure.json',result);print(result)
if __name__=='__main__':
 with job():study()
