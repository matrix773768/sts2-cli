"""Optional transport sample. Frozen CD1 natural train partition only. Physical tape re-observation, no new search."""
from menus2 import *
OE=ROOT/'outer-explore-0/main';OR=ROOT/'outer-route-1/main'
def revisit(r,obs):
 if r['status']not in ['Boss2Clear','Death']:return dict(s=r['seed'],status=r['status'],entries=[])
 obs.stdin.write(raw(dict(seed=r['seed'],tape=r['tape']))+b'\n');obs.stdin.flush()
 a=orjson.loads(obs.stdout.readline())
 assert a and a['fp']==r['fp'] and a['end']==r['end']and a['death']==(r['status']=='Death')
 out=[]
 for f in a['fights']:
  if f['room']!='Boss':continue
  x=f['state']
  assert f['act']==x['act']and f['before'][6]==len(x['deck'])
  if f['act']==2:assert f['win']==(r['status']=='Boss2Clear')
  out.append(dict(boss=f['enc'],a=f['act'],h=f['before'][0],m=x['max'],g=x['gold'],deck=[cn(c)for c in x['deck']],relic=[k for k,t in x['relics']],pot=x['potions'],y=int(f['win']),enc=[c['enchantments']for c in x['deck']]))
 return dict(s=r['seed'],status=r['status'],entries=out)
def register():
 q=OE/'register.json.gz';v=read(q);meta=read(OR/'observer.json')
 p=A/meta['path'];assert fh(p)==meta['sha256']
 return v,p,dict(observer=fh(p),groups=fh(q))
def run():
 z,exe,pins=register();t=time.monotonic();parts=z['groups'];seen=set()
 stat=Counter()
 with subprocess.Popen([exe],stdout=subprocess.PIPE,stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)as obs:
  for i,q in enumerate(parts):
   guard();p=A/q['path'];assert p.stat().st_size==q['bytes']and fh(p)==q['sha256']
   dest=U/f'p0/{i:03}.gz'
   if not dest.exists():put(dest,[revisit(x,obs)for x in read(p)['rows']])
   a=read(dest)
   for d in a:
    assert d['s']not in seen
    seen.add(d['s']);stat[d['status']]+=1
   if (i+1)%10==0 or i in (0,len(parts)-1):update('CD1',i+1,len(parts),t,unique=len(seen))
  obs.stdin.close();assert obs.wait(timeout=15)==0
 assert set(seen).isdisjoint(r['seed']for r in sources())
 put(X/'p0.json',dict(pins=pins,total=len(seen),stat=stat))
 print(len(seen),stat)
def training0():
 z,_,pins=register();assert pins==read(X/'p0.json')['pins']
 for i in range(len(z['groups'])):
  yield from read(U/f'p0/{i:03}.gz')
if __name__=='__main__':
 with job():run()
