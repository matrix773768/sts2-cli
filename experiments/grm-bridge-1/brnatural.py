"""Natural endpoint aggregation, eligibility and traceable loss review."""
from brstats import *
from brplay import result
from brpanel import query,public
from brfeatures import fingerprint
def summarize(item):
 r,d=item;p=U/r[2];assert fh(p)==r[3]
 a=read(p);w=a['world'];assert a['status']==d['status']
 m=a['model_requests'];c=[x for x in m if x['kind']=='card' and x['reason']=='candidate']
 act=bool(w['act2_milestones']['act2_open']);known=act or a['status']!='ActionLimit'
 z=dict(world=r[0],arm=r[1],path=r[2],hash=r[3],status=a['status'],**d['metrics'],act2=int(act)if known else'?',eligible=len(c),skip=sum(x['choice']==3 for x in c),change=sum(x['choice']!=x['base']for x in c),resumed=0,
  wall=r[5],cpu=r[6]*1e-9,decision=r[7]*1e-9,reader=d['reader_cpu']*1e-9,spent=sum(f['potions']for f in w['settled']),battles=d['battles'],steps=w['steps'],evidence=d['verification'],unresolved=int(a['status']=='ActionLimit'))
 end=w['ov_end'];z.update(cards=len(end['deck']),up=sum(c['level']>0 for c in end['deck']),relics=len(end['relics']),hp=end['hp'])
 for v in d['entries']:
  for k in ('enemy','hp','cap','up','cards','relics','spent','win','damage','finish','ratio'):z['boss'+str(v['act'])+'_'+k]=v[k]
 for k,q in d['calls'].items():
  if k.startswith('card/'):z[k]=q
 if (U/f'secondary/{r[0]}-{r[1]}.json').exists():
  for key in list(z):
   if key.startswith('boss')or key.startswith('card/'):del z[key]
  z.update(clear1='?',clear2='?',act2='?',reach1='?',reach2='?',status='unresolved',evidence='supplemental-v2',unresolved=1,changed=0,change=0,skip=0,eligible=0,spent=None,battles=None,steps=None,hp=None,cards=None,relics=None,up=None)
 return z
def menus(a):return {x['step']:x for x in a['model_requests']if x.get('reason')=='candidate'and x['kind']=='card'}
def divergence(x,y):
 a,b=menus(x),menus(y)
 u=x['world']['tape'];v=y['world']['tape']
 for t,(l,r)in enumerate(zip(u,v)):
  if l==r:continue
  assert t in a and t in b and a[t]['choice']==l and b[t]['choice']==r
  assert query(x,t)==query(y,t)
  return t
 assert len(u)==len(v)
def card(p,d):
 if len(d['deck'])==len(p['deck']):return 'skip'
 return '+'.join(c['kind']for c in d['deck'][len(p['deck']):])
def case(role,pair,t,p):
 from brmath import measure
 x,y=pair;v=public(query(x,t));pre=v['pre'];stats,cost=measure(v,p.programs)
 candidates=[card(pre,d)for d in v['states']]
 r=dict(label=role,world=x['seed'],step=t,boss=pre['boss'],act=pre['act'],floor=pre['floor'],hp=pre['hp'],menu=candidates)
 for a in pair:
  k=a['arm'];m=menus(a)[t]
  r[k]=dict(choice=m['choice'],picked=candidates[m['choice']],scores=m['scores'],base=m['base'],status=a['status'],last={f:a['world']['settled'][-1][f]for f in ['enc','room','win','hp','entry','potions']})
 u,l=[r[g]['choice']for g in ['M','X']]
 changes=[]
 for h in stats:
  values=h['values']
  changes.append(dict(id=h['id'],M=values[u],X=values[l],dif=values[u,2]-values[l,2]))
 r['measurements']=sorted(changes,key=lambda a:-abs(a['dif'])if np.isfinite(a['dif'])else 0)[:5]
 put(U/f'review/{role}.gz',dict(summary=r,root=v,all=stats,cost=cost))
 return r
def readouts(k):
 from brpolicy import Player
 name='practice'if k=='pilot'else'natural';s=ids(name)
 p=Player(k);t=time.monotonic();o=list(result(name));assert [(r[0],r[1])for r,d in o]==[(i,a)for i in s for a in ARMS]
 with ProcessPoolExecutor(3)as pp:
  rows=list(pp.map(summarize,o,chunksize=6))
 byarm={a:[z for z in rows if z['arm']==a]for a in ARMS}
 mapping={a:[r['clear2'] for r in v]for a,v in byarm.items()}
 tab(name+'-receipts',rows)
 out=['world,L,X,Phi,M']+[','.join(map(str,[i,*[mapping[a][j]for a in ARMS]]))for j,i in enumerate(s)]
 put(X/f'{name}.csv','\n'.join(out)+'\n')
 summary=[];bosses=[];elig=[]
 for a,rr in byarm.items():
  names=['clear1','act2','clear2','reach1','reach2','battles','steps','spent','eligible','cards','up','relics','hp','wall','cpu','decision','reader']
  wins=sum(z['clear2']==1 for z in rr);n=sum(x['eligible']for x in rr)
  summary.append(dict(arm=a,assigned=len(rr),wins=wins,unresolved=sum(z['unresolved']for z in rr),**{v:avg(x[v]for x in rr)for v in names},skip=sum(x['skip']for x in rr)/n,changed=sum(x['change']for x in rr)/n,lower=wins/len(rr),upper=(len(rr)-sum(z['clear2']==0 for z in rr))/len(rr)))
  for nm in sorted({q for w in rr for q in w if q.startswith('card/')}):elig.append(dict(arm=a,reason=nm,count=sum(w.get(nm,0)for w in rr)))
  for i in (1,2):
   tag=f'boss{i}_'
   reached=[z for z in rr if tag+'enemy'in z]
   for boss in ['all',*sorted({z[tag+'enemy']for z in reached})]:
    q=[z for z in reached if boss=='all'or z[tag+'enemy']==boss]
    bosses.append(dict(arm=a,act=i,boss=boss,n=len(q),**{v:avg(z[tag+v]for z in q)for v in ['win','hp','ratio','up','cards','relics','spent','damage','finish']}))
 pairs=[];common=[]
 for a,b in COMPARISONS:
  for field in ('clear2','clear1','act2','reach1','reach2'):
   a0,b0=([r[field]for r in byarm[c]]for c in (a,b))
   pairs.append(dict(pair=a+'-'+b,field=field,**paired(a0,b0,[a,b,field])))
  for i in [1,2]:
   key=f'boss{i}_';r=[(x,y)for x,y in zip(byarm[a],byarm[b])if key+'enemy'in x and key+'enemy'in y]
   for e in ['all',*sorted({x[key+'enemy']for x,y in r})]:
    h=[(x,y)for x,y in r if e=='all'or x[key+'enemy']==y[key+'enemy']==e]
    if h:
     d={k:avg(x[key+k]-y[key+k]for x,y in h)for k in ['hp','up','cards','relics','spent']}
     common.append(dict(pair=a+'-'+b,act=i,enemy=e,**paired([x[key+'win']for x,y in h],[y[key+'win']for x,y in h],[a,b,i,e]),**d))
 for file,data in [('summary',summary),('boss',bosses),('common',common),('pairs',pairs),('eligibility',elig)]:
  if data:tab(name+'-'+file,data)
 cases={};div=[];best=-1
 for j,i in enumerate(s):
  x,y=[read(U/byarm[a][j]['path'])for a in ['M','X']]
  if any(byarm[a][j]['unresolved']for a in ['M','X']):continue
  step=divergence(x,y)
  if step is None:continue
  u,v=mapping['M'][j],mapping['X'][j]
  q=menus(x)[step];conf=max(q['scores']);div.append(dict(world=i,step=step,X=menus(y)[step]['choice'],M=q['choice'],pred=conf,Mwin=u,Xwin=v))
  if (u,v)==(1,0):cases.setdefault('rescue',(j,step))
  if (u,v)==(0,1):cases.setdefault('loss',(j,step))
  if u==0 and conf>best:cases['confident']=(j,step);best=conf
 if div:tab(name+'-divergence',div)
 cases={c:case(name+'-'+c,[read(U/byarm[a][j]['path'])for a in ['M','X']],step,p)for c,(j,step)in cases.items()}
 put(X/(name+'-cases.json'),cases)
 print(name,len(s),len(div),[(r['pair'],r['mean'])for r in pairs if r['field']=='clear2'],time.monotonic()-t)
if __name__=='__main__':
 with job():readouts(sys.argv[1])
