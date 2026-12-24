"""Union on identical physical history only. All nomination uses public search logs, never realized outcomes."""
from pobase import *
import tgmetrics as m,gc
arms=['P','F','F1','P@384']
def refs(arm,h):
 a=h['target'];events=defaultdict(list);edges={}
 n=h['count']
 assert len(a['labels'])==n
 for p,*l in a['edges']:
  q=tuple(p)
  if q in edges:assert edges[q]==l
  edges[q]=l
 for p,e in a['hits']:
  events[tuple(p)].append(e[1])
 ans=[]
 for i,(o,ms) in enumerate(zip(h['options'],a['labels'])):
  path=tuple(o['actions']);kind=[];ids=[];hit=[];from0=a['root']['n'];last=from0['id']
  changes=from0['used'];forced=from0['forced'];first=None;back=False;window=False;trail=[]
  for k in range(1,len(path)+1):
   p=path[:k];card,t,legal,name,normal,wide,en,life=edges[p]
   kind.append(('card',card,name)if card!=None else('choice',path[k-1]))
   if t!=None:ids.append(t)
   if normal:
    assert t in legal
    if first is None:first=t
    if last is not None and last!=t:
     if last in legal:
      changes+=1
      if t in trail:back=True
      if t in events.get(p,[]):window=True
     else:forced+=1
    last=t;trail.append(t)
   hit+=events.get(p,[])
  assert ms['n']==dict(id=last,used=changes,forced=forced)
  term=o['end'].get('terminal')
  item=dict(path=path,line=tuple(kind),targets=tuple(ids),first=first,trail=trail,changes=changes,wide=ms['w']['used'],back=back,
      window=window,kills=list(dict.fromkeys(hit)),end='win'if term and o['end']['hp']>0 else 'loss' if term else 'C',
      hp=o['end']['hp']if term else None,score=h.get('scores',[None]*n)[i] if n>1 else None,
      seen={arm:i},eligible={arm:i in h.get('co',{}).get('local',[0,0,{}])[2].get('eligible',range(n))if h.get('co',{}).get('local') and len(h['co']['local'])>=3 and isinstance(h['co']['local'][2],dict)else None})
  ans.append(item)
 return ans
def priority(x):
 return (dict(win=3,C=2,loss=0)[x['end']],x['hp']if x['end']!='C' else x['score']if x['score']is not None else -1e6,tuple(-k for k in x['path']))
def best(xs):return max(xs,key=priority,default=None)
def combine(heads):
 pool={}
 for arm,h in heads.items():
  for k in refs(arm,h):
   p=k['path']
   if p not in pool:pool[p]=k;continue
   prev=pool[p]
   for name in ('line','targets','first','trail','changes','wide','back','kills','end','hp'):assert prev[name]==k[name],(name,p)
   if prev['score']==None:prev['score']=k['score']
   elif k['score']!=None:assert abs(prev['score']-k['score'])<0.01,(p,prev['score'],k['score'])
   prev['seen'].update(k['seen']);prev['eligible'].update(k['eligible'])
 return list(pool.values())
def coverage(g,heads,e):
 allc=[x for x in g if x['end']=='C' and x['score']is not None];top=best(allc)
 wins=[x for x in g if x['end']=='win']
 out=dict(roots=1,size=len(g),terminal=len(wins),priced=len(allc),heads=len(heads),narrow=sum(x['changes']>0 for x in g),
     double=sum(x['changes']>1 for x in g),returning=sum(x['back'] and x['changes']==2 for x in g),wide=sum(x['wide']>0 for x in g),
     window=sum(x['window']for x in g),kill=len([x for x in g if x['kills']]),winning=int(bool(wins)),
     topShift=int(bool(top)and top['changes']>0),anyC=int(bool(top)),onlyC=int(not wins and bool(top)))
 for k in ('P','F','F1','P@384','fit0','fit1','return','broad0','broad1'):
  use=[x for x in g if k in x['seen'] or k=='fit0' and not x['changes'] or k=='fit1' and x['changes']<=1 or k=='return' and(x['changes']<=1 or x['back'] and x['changes']==2)or k=='broad0'and not x['wide']or k=='broad1'and x['wide']<=1]
  out[k+'size']=len(use)
  if wins:
   v=best(x for x in use if x['end']=='win')
   out[k+'win']=int(v is not None)
   out[k+'hpMatch']=int(v!=None and v['hp']==best(wins)['hp'])
  if top and not wins:
   opt=best(x for x in use if x['end']=='C' and x['score']!=None)
   l=top['score']-opt['score'] if opt else None
   out[k+'gap']=l
   for t in (0.001,.25,1,3):
    out[k+str(t)]=int(l!=None and l<=t)
    out[k+'split'+str(t)]=out[k+str(t)]*out['topShift']
 return dict(**e,**out)
def pick(g,heads,rec,e):
 if len(g)<2:return None
 opts=sorted(g,key=priority,reverse=True);a=opts[0];route={}
 def add(role,x):
  if x:route[role]=x
 def choose(key,rule,ref=None):
  can=[x for x in opts if rule(x)]
  if ref:
   pure=[x for x in can if x['line']==ref['line']and x['targets']!=ref['targets']]
   if pure:can=pure
  if can:add(key,can[0])
 p=rec['P']if 'P'in rec else next(iter(rec.values()))
 sel=next((x for x in opts if list(x['path'])==p['commit']),None)
 add('paid',sel)
 add('free',a)
 choose('focus',lambda x:not x['changes'])
 choose('one',lambda x:x['changes']<=1)
 choose('back',lambda x:x['changes']==2 and x['back'])
 choose('split',lambda x:x['changes']==1,route.get('focus'))
 f=route.get('focus',a)
 choose('other',lambda x:f['first'] is not None and x['first'] not in (None,f['first']),f)
 alive=e['alive']
 killable=[t for t in alive if any(t in x['kills']for x in opts)]
 if e['enc']=='QUEEN_BOSS':killable=[t for t in killable if t in e['torch']]
 if killable:
  uid=killable[0]
  kill=next(x for x in opts if uid in x['kills'])
  add('kill',kill)
  choose('wait',lambda x:uid not in x['kills'] and x['end']!='win' and not x['kills'],kill)
  if 'wait'not in route:choose('wait',lambda x:uid not in x['kills']and x['end']!='win',kill)
  if 'wait'in route and kill['line']!=route['wait']['line']:
   # A near-alternative with the exact same cards addresses the allocation question.
   q={x['line']:x for x in reversed(opts)if uid not in x['kills']and not x['kills']and x['end']!='win'}
   v=next((x for x in opts if uid in x['kills'] and x['line']in q),None)
   if v and kill['end']!='win':add('kill',v);add('wait',q[v['line']])
 else:uid=f['first']if f['first']in alive else alive[0]
 if 'focus'in route and 'split'in route and route['focus']['line']!=route['split']['line']:
  z={x['line']:x for x in reversed(opts) if not x['changes']}
  y=next((x for x in opts if x['changes']==1 and x['line']in z),None)
  if y:add('pureF',z[y['line']]);add('pureS',y)
 if len({x['path']for x in route.values()})<2:return
 return dict(**e,goal=uid,paid=p,selection=rec,foundKill=any(x['end']=='win'or x['kills'] for x in g),
   proposed=route,waiting='wait'in route,defeatDelay='wait'in route and 'P'in route['wait']['seen'],
   barrier=any(z['stats']['chance'] for z in heads.values()),n=len(g),timing='wait'in route and 'kill'in route,
   hasSplit='focus'in route and 'split'in route,changed=any(u['commit']!=p['commit']for u in rec.values()))
def getfile(tag,i,j,k):return Q/'trials'/tag/'raw'/str(i)/f'{j}-{k}.gz'
def analyze(z):
 gc.disable()
 tag,i,j,roles=z
 a={k:read(getfile(tag,i,j,k))['record']for k in roles}
 if not all(x['verified'] for x in a.values()):return [],[],[]
 w={k:v['world']for k,v in a.items()};leaders={k:{t['step']:t for t in v['search_log']}for k,v in w.items()}
 main=w['P'];foe=main['settled'][0]['enc'];world=a['P']['seed']
 selected=[];results=[];splits=[]
 for k,b in w.items():
  if b['tape']!=main['tape']:
   d=m.delta(a['P'],a[k],main['tg'],b['tg'])
   splits.append([tag,i,j,k,d])
 for pos,h in leaders['P'].items():
  r=main['tg'][pos];alive=[t for t,e in zip(r['ids'][1],r['b']['enemies'])if e['hp']>0]
  if len(alive)<2:continue
  cells=[m.action(r,d)for d in range(len(r['menu']))if d!=r['mask']]
  flex=any(len(y.get('legal',[]))>=2 for y in cells)
  if not flex:continue
  heads={k:u[pos]for k,u in leaders.items()if pos in u and w[k]['tape'][:pos]==main['tape'][:pos]}
  assert all(w[k]['tg'][pos]['b']==r['b']and w[k]['tg'][pos]['ids']==r['ids']and w[k]['tg'][pos]['menu']==r['menu'] for k in heads)
  g=combine(heads)
  e=dict(tag=tag,i=i,j=j,seed=world,enc=foe,at=pos,turn=r['b']['round'],alive=alive,hit=sum(len(y.get('legal',[]))>=2 and y['kind']=='ordinary'for y in cells),
   torch=[t for t,x in zip(r['ids'][1],r['b']['enemies'])if 'TorchHead'in x['kind']],public=sig([r['b'],r['ids'],r['menu'],r['mask']]),same=len(heads)==len(w))
  if len(heads)==len(w):results.append(coverage(g,heads,e))
  k=pick(g,heads,{u:m.decision(w[u],v)for u,v in heads.items()},e)
  if k:selected.append(k)
 return results,selected,splits
def run(tag,workers='6'):
 v=read(Q/'trials'/tag/'start.json')['desc']
 tasks=[(tag,i,j,a)for _,i,js,_,a,_ in v for j in js];allrows=[];noms=[];delta=[]
 with ProcessPoolExecutor(int(workers))as pool:
  for n,(a,b,c)in enumerate(pool.map(analyze,tasks),1):
   allrows.extend(a);noms.extend(b);delta.extend(c)
   if n%20==0:check();progress('common roots',tag=tag,n=n,total=len(tasks))
 p=Q/'panel'/tag;put(p/'union.gz',allrows);put(p/'options.gz',noms);put(p/'diverge.gz',delta)
 print(now(),tag,len(tasks),len(allrows),len(noms),len(delta),Counter(q['enc']for q in noms if q['timing']).most_common(3))
