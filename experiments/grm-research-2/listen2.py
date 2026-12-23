"""Offline native observation of decisions already taken. Never called by a controller."""
from base2 import *
from pilot2 import result
@contextlib.contextmanager
def listener():
 info=lock('observer');p=U/info['binary']['path']
 assert fh(p)==info['binary']['hash'] and fh(HERE/'trace2.rs')==info['source']
 with subprocess.Popen([p],stdout=subprocess.PIPE,stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)as proc:
  yield proc
  proc.stdin.close();assert proc.wait(timeout=15)==0
def readback(proc,ref,t):
 if ref[2].startswith('technical/'):return None
 p=U/ref[2];assert fh(p)==ref[3]
 a=read(p);w=a['world']
 proc.stdin.write(raw(dict(seed=a['seed'],t=t,tape=w['tape']))+b'\n');proc.stdin.flush()
 z=orjson.loads(proc.stdout.readline());assert z is not None,(a['seed'],t)
 assert z['end']==w['ov_end']and z['fp']==w['hash']and z['death']==(a['status']=='Death')
 assert len(z['fights'])==len(w['settled'])+int(a['status']=='ActionLimit')
 for j,b in zip(z['fights'],w['settled']):
  assert j[0]==b['entry_step']and j[3]==b['enc']and j[4]==b['room']and j[5]==b['entry']
 stats=Counter();fight=defaultdict(list);last=-1
 for row in z['events']:
  h,i,turn,hand,legal,c,typ,l,e,after,m,v,m1,v1,cost=row
  assert i>last and i>t and i>=z['fights'][h][0]
  assert not legal or hand
  assert c!='Tremble'or (legal and hand)
  fight[h].append(row);last=i
 return dict(fights=[dict(step=j[0],act=j[1],floor=j[2],enc=j[3],room=j[4],entry=j[5],copies=j[6],win=b['win'],end=b['hp'],events=fight[i])for i,(j,b)in enumerate(zip(z['fights'],w['settled']))if j[0]>t],seed=a['seed'],t=t,status=a['status'],hash=ref[3])
def pilot():
 cnt=Counter()
 with listener()as proc:
  for r,_ in result('parity'):
   x=readback(proc,r,0)
   for f in x['fights']:
    cnt['enc']+=1
    for i,v in enumerate(f['events']):
     if not v[5]:continue
     cnt['plays']+=1
     if v[5]=='Tremble':cnt['T']+=1;cnt['up']+=int((v[13]or 0)>v[11]);cnt['free']+=int(v[-1]==0)
     if v[6]=='Attack':cnt['attack']+=1;cnt['vulnerable']+=int(v[11]>0)
  print(cnt)
 assert cnt['up']>0 and cnt['attack']>0
 put(X/'observer-test.json',cnt)
def observe():
 singles=read(U/'singles.gz');a=[r for r,_ in result('alternatives')];l={r[0]:r for r,_ in result('opportunities')};t=time.monotonic()
 with listener()as proc:
  for i in range(0,len(singles),32):
   p=U/f'observed/{i:04d}.gz';guard()
   if p.exists():continue
   out=[]
   for z in singles[i:i+32]:
    s=z['s'];u=l[s];v=a[z['record']]
    assert s==v[0]
    if z['base']!=z['target']:u,v=v,u
    out.append(dict(z=z,T=readback(proc,u,z['step']),A=readback(proc,v,z['step'])))
   put(p,out)
   if i%384==0 or i+len(out)==len(singles):update('offline-events',i+len(out),len(singles),t)
def features(e):
 # First subsequent regular, elite or boss combat. The comparison uses the same encounter.
 plays=[v for v in e if v[5]]
 t=[r for r in plays if r[5]=='Tremble'];ups=[r for r in t if r[13]!=None and r[13]>r[11]]
 attacks=[r for r in plays if r[6]=='Attack'and r[10]==1]
 return dict(inhand=any(r[3]for r in e),legal=any(r[4]for r in e),played=bool(t),pluses=bool(ups),count=len(t),attacks=len(attacks),vuln=sum(r[11]>0 for r in attacks),any_vuln=any(r[11]>0 for r in attacks),same_turn=any(any(r[11]>0 and r[1]>u[1]and r[2]==u[2]for r in attacks)for u in ups))
def tabulate():
 data=[r for p in sorted((U/'observed').glob('*.gz'))for r in read(p)];assert len(data)==len(read(U/'singles.gz'))
 skip=Counter();rows=[];stats=Counter()
 for u in data:
  z=u['z'];s=z['s'];x,y=u['T'],u['A']
  if x is None or y is None:skip['native']+=1;continue
  if not x['fights']or not y['fights']:skip['no_next']+=1;continue
  p,q=x['fights'][0],y['fights'][0]
  if (p['act'],p['floor'],p['enc'])!=(q['act'],q['floor'],q['enc']):skip['different_encounter']+=1;continue
  v=dict(seed=s,step=z['step'],kept=int(z['base']==z['target']),gate=int(z['gate']),enc=p['enc'],first=z['first'],alt=z['name'])
  for tag,r in zip(['T','A'],[p,q]):
   v.update({tag+k:int(value)for k,value in features(r['events']).items()})
   v.update({tag+k:r[k]for k in ['entry','end','copies','win']})
  v['swing']=(p['end']-p['entry'])-(q['end']-q['entry'])
  rows.append(v)
 tab('next-encounter',rows)
 results=[]
 for k in ['all','kept','declined','gate']:
  group=[v for v in rows if k=='all'or (k=='kept'and v['kept'])or (k=='declined'and not v['kept'])or (k=='gate'and not v['kept']and v['gate'])]
  a=np.array([v['swing']for v in group]);stats=Counter()
  for v in group:stats.update({t:int(f)for t,f in v.items()if t.startswith(('T','A'))})
  results.append(dict(group=k,n=len(group),net=a.mean(),se=a.std(ddof=1)/math.sqrt(len(a)),tie=int((a==0).sum()),dual_loss=sum(not v['Twin']and not v['Awin']for v in group),**stats))
 tab('trace',results);put(X/'trace-exclusions.json',skip);print(skip,results[2])
if __name__=='__main__':
 with job():
  if sys.argv[1]=='pilot':pilot()
  else:observe();tabulate()
