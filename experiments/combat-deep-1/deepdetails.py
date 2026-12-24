"""Anonymous case index and resource accounting; executed only after all panels are closed."""
from pobase import *
import deepreview as rr,deepstat as ds,statistics as st,gc
def mean(a):return st.fmean(a)if a else None
def q(a,x):
 if not a:return None
 items=sorted(a);return items[round((len(items)-1)*x)]
def physical(tag,v):return rr.armfile(tag,v)
def pair(z,a,b):
 g=ds.as_grid(z);idx=g[a].keys()&g[b].keys()
 if not idx:return None
 def grade(j):return [mean([g[arm][n][j]for n in idx])for arm in [a,b]]
 score=grade(0)
 return dict(hp=score,delta=score[0]-score[1],win=grade(1),drinks=grade(2),n=len(idx))
def signal(row,seed,step,w,tape,paths):
 x=row['book'];b=w['depth']['obs'][step]
 return dict(seed=seed,step=step,hand=[[c['kind'],c['cost'],c['level']]for c in b[0]['hand']],
    enemies=[[a['kind'],a['hp'],a['block']]for a in b[0]['enemies']],hero=b[0]['hp'],
    state=row['public'],paths={name:dict(id=i,p=x['pool'][i]['path'],first=b[1][x['pool'][i]['path'][0]],kind=x['pool'][i]['kind'],
          prior=x['pool'][i]['prior'],D1=mean([r['score'][0]for r in row['rows']if r['j']==i]),
          D2=mean([r['score'][1]for r in row['rows']if r['j']==i]))for name,i in paths.items()})
def rootcase(row):
 import deepstrata
 tag,anc,r=deepstrata.readroot(row['i'])
 a=physical(tag,r['arms']['matrix']);x=a['x'];w=a['a']['world'];c=x['choice']
 evidence=rr.lookup('value',row['i'])
 acts={}
 for v in evidence['arms'].values():
  if v['k']!=0 or v['status']!='ok':continue
  roles=[k for k in v['names']if k in ('P','Sync','D1','Top','Race','Race4')]
  if not roles:continue
  u=physical('value',v)['a']['world']['settled'][0]
  acts[','.join(roles)]=[event[2]for event in u['actions'][x['step']:x['step']+len(v['path'])]]
 return dict(ancestor=anc,unit=row['i'],fight=r['j'],enc=row['enc'],turn=x['character']['turn'],rank=row['rank'],M=row['M'],keys=8,
   event=signal(x,r['seed'],x['step'],w,None,{k:c[k]for k in ('P','Sync','D1','Race','Top','Race4')}),action=acts,
   contrast=pair(row,'Sync','D1'),proof=r['arms']['matrix']['artifact']['hash'])
def roots(z):
 v=[r for r in z if r['status']=='ok'and r['data']]
 different=[r for r in v if r['change']];examples={}
 for name,group,metric in [('best',different,lambda x:pair(x,'Sync','D1')['delta']),
      ('worst',different,lambda x:-pair(x,'Sync','D1')['delta']),
      ('low',different,lambda x:x['rank']),('reveal',[x for x in v if x['mode']in ('B','C','D')],lambda x:int(x['change'])),
      ('pricing',[x for x in v if x['chosen']['D1']!=x['chosen']['P']],lambda x:x['M'])]:
  if group:examples[name]=rootcase(max(group,key=metric))
 out=dict(usable=len(v),N=len(z),changed=len(different),offers=sum(r['M']for r in v),m50=q([x['M']for x in v],.50),
      m95=q([x['M']for x in v],.95),m1=sum(x['M']==1 for x in v),stops=sum(bool(x['fallback'])for x in v),
      channels=Counter(x['mode']for x in v),ties=sum(x['tie']for x in v),immediate=sum(x['instant'] for x in v),
      threats=sum(x['winProof']for x in v),multi=sum(x['multi']for x in v),ordered=Counter(x['room']for x in v),
      wall50=q([x['service']for x in v],.5),wall95=q([x['service']for x in v],.95),cpu=sum(x['cpu']for x in v),
      confirmations=sum(len(x['data'])for x in v),different={a:sum(x['chosen'][a]!=x['chosen']['Sync']for x in v)for a in v[0]['chosen']},
      changes={a:sum(x['chosen'][a]!=x['chosen']['P']for x in v)for a in v[0]['chosen']},
      nominal={a:sum(x[a]for x in v)for a in ('K','nominal')})
 complete=[r for r in v if 'half'in r]
 out['split']={}
 for label,group in [('comparable',complete),('changed',[r for r in complete if r['change']]),('low',[r for r in complete if r['rank']>4])]:
  out['split'][label]=dict(n=len(group),donors=len(set(r['ancestor']for r in group)),
   agreement=[sum(r['half'][j][0]==r['half'][j][1]for r in group)for j in [0,1]],
   gain=mean([r['d2Edge']for r in group]),margin=mean([r['d1Edge']for r in group]),top=sum(r['publicTop']for r in group),
   both=sum(all(k==r['chosen']['Sync']for k in r['half'][1])for r in group),
   none=sum(all(k!=r['chosen']['Sync']for k in r['half'][1])for r in group))
 return out,examples
def worker(ix):
 gc.disable();z=rr.lookup('fight',ix);count={};cases=[];stats=[]
 if z['status']!='ok':return count,cases,stats
 for arm,v in z['arms'].items():
  if v['status']!='ok':continue
  c=Counter();elapsed=[]
  for k in ['roots','cpu','policy','wall','transfers','quotes','outside','actor','charged','changed','depth','bind','delay']:c[k]+=v[k]
  c['fights']=1;c['triggered']+=int(v['depth']>0)
  c['head']=sum(m for k,m in v['calls'].items()if k.endswith('/calls'))
  c['headItems']=sum(m for k,m in v['calls'].items()if k.endswith('/batch'))
  c['proofwall']=sum(u['wall']for u in v['proof']);c['proofreads']=sum(u['requests']for u in v['proof']if not u.get('cached'))
  c['replayHit']=sum(u['requests']for u in v['proof']if u.get('cached'))
  if arm not in ('P','Width'):
   a=physical('fight',v);w=a['world'];f=w['settled'][0];paid=w['por'].get('decisions',[])
   turn=w['depth']['obs'][-1][0]['round'];first=None;n=0
   for x in paid:
    if 'passThrough'in x:c['pass.'+x['passThrough']]+=1;continue
    elapsed.append(x['seconds']);c['state.'+x['rebind']]+=1;c['plans']+=x['plans'];c['displaced']+=len(x['displaced'])
    c['pool']+=len(x['book']['pool']);c['revert']+=bool(x['stop'])
    if x['decision']:
     c['screen']+=len(x['decision']['order']);c['final']+=len(x['decision']['kept'])
     c['priced']+=len(x['decision']['paid']);c['rounding']+=x['decision']['q']-len(x['decision']['paid'])
    c['low']+=int(x['book']['order'].index(x['chosen'])>=4)
    ce=x['certificate']
    if ce:
     c['cert']+=1
     if ce['waived']:
      n+=1;c['sacrifices']+=1;c['first']+=int(n==1)
      first=ce['deadline']if first is None else first
      h=dict(unit=ix,ancestor=z['ancestor'],j=z['j'],enc=z['enc'],arm=arm,step=x['step'],start=first,deadline=ce['deadline'],
        end=turn,ordinal=n,extension=max(0,turn-ce['deadline']),cumulative=max(0,turn-first),reason='complete batch above proof',
        trueHP=f['hp'],trueWin=f['win'],trueDrinks=f['potions'],due=ce['hp'],expect=ce['expected'],known=ce['deathsKnown'],sample=ce['sample'],adverse=ce['adverse'])
      stats.append(h)
    if (x['rebind']=='bound' or (x['rebind']=='new-observation'and ix<12)or (ce and ce['waived']))and len(cases)<6:
     event=signal(x,a['seed'],x['step'],w,None,dict(parent=x['book']['parent'],pick=x['chosen']))
     cases.append(dict(arm=arm,unit=ix,ancestor=z['ancestor'],j=z['j'],enc=z['enc'],rebind=x['rebind'],waived=bool(ce and ce['waived']),
         cert=ce,end=turn,hp=f['hp'],potions=f['potions'],event=event,hash=v['artifact']['hash']))
  count[arm]=(c,elapsed)
 return count,cases,stats
def details(data):
 root,samples=roots(data['value'])
 totals=defaultdict(Counter);latency=defaultdict(list);wall=defaultdict(list);examples={};risk=[]
 with ProcessPoolExecutor(6)as pool:
  for idx,(t,cases,stats)in enumerate(pool.map(worker,range(len(data['fight'])),chunksize=4)):
   for arm,(v,z)in t.items():totals[arm].update(v);latency[arm].extend(z);wall[arm].append(v['wall'])
   for y in cases:
    if y['rebind']=='new-observation':examples.setdefault('expired',y)
    if y['rebind']=='bound':examples.setdefault('match',y)
    if y['waived']:
     examples.setdefault('risk',y)
     if not y['hp']:examples.setdefault('failure',y)
   risk.extend(stats)
   if idx%256==0:check(1e9);progress('cases',done=idx,total=len(data['fight']))
 for k,c in totals.items():
  c['wall50']=q(wall[k],.5);c['wall95']=q(wall[k],.95);c['paid50']=q(latency[k],.5);c['paid95']=q(latency[k],.95)
 assert len(risk)==len(read(Q/'risk-list.gz'))
 if risk:table(X/'waivers.csv',risk)
 raw={};extra=[]
 for arm in ['Carry','Fresh','Top']:
  d=[t for t in risk if t['arm']==arm and t['ordinal']==1];u=[x for x in data['risk']if x.get('arm')==arm and x.get('first')]
  y=[pair(t,'risk','due')for t in u if t['data']]
  deaths=sum(t['n']*(1-t['win'][0])for t in y);n=sum(t['n']for t in y)
  raw[arm]=dict(n=len(d),lost=sum(not t['trueWin']for t in d),delayed=sum(t['extension']>0 for t in d),
   totalDelay=sum(t['extension']for t in d),actualDelta=mean([t['trueHP']-t['due']for t in d]),
   averageExpected=mean([t['expect']-t['due']for t in d]),nTrials=n,trialDeaths=deaths,unique=len({x['ancestor']for x in d}))
  for item in u:
   for a in [t for t in item['data']if 'risk'in t[1]and not t[2][1]]:
    if len(extra)<8:extra.append([item['i'],arm,item['step'],a[0]])
 d3=[]
 for i in range(8):
  def get(tag):
   t=Q/'dev'/tag
   return rr.unpack(read(t/'index'/f'{i}.gz')['arms']['root']['artifact'],t)['x']
  x=get('pool');y=get('depth3');assert x['public']==y['public']
  v={(r['j'],r['h']):r['score']for r in y['rows']}
  assert all(v[a['j'],a['h']][:2]==a['score']for a in x['rows'])
  shifts=[q[2]-q[1]for q in v.values()]
  d3.append(dict(i=i,offers=len(x['book']['pool']),D1=x['choice']['D1'],D2=x['choice']['Sync'],D3=y['choice']['D3'],
     delta=mean(shifts),absDelta=mean(list(map(abs,shifts))),seconds2=x['seconds'],seconds3=y['seconds']))
 table(X/'d3.csv',d3)
 put(X/'cases.json',dict(root=samples,fight=examples,deathTrials=extra))
 table(X/'cost.csv',[dict(arm=k,**d)for k,d in totals.items()])
 return dict(root=root,risk=raw,cost=totals,d3=d3)
