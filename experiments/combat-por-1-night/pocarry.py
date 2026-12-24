"""Descriptive only, after disclosure. Inventory differences among both-reaching natural pairs.
Equality of displayed resources is weaker than restoration of a common battle entrance.
"""
from pobase import *
from statistics import fmean
from podecompose import roots
from poresults import write_csv
def entry(task):
 s,k,ticket,j,verify_all=task
 p=Q/'runs'/j['tag']
 data=(p/ticket['path']).read_bytes()
 assert len(data)==ticket['size']and sha(data)==ticket['hash']
 # Read prefix containing the checked native projection, with full fallback.
 with gzip.GzipFile(fileobj=io.BytesIO(data))as gz:b=gz.read(384*1024)
 marker=b'"ov_fights":'
 try:
  assert b.count(marker)==1
  seq=json.JSONDecoder().raw_decode(b.split(marker,1)[1].decode('utf8',errors='ignore'))[0]
 except (AssertionError,ValueError,IndexError):
  seq=None
 if seq is None or verify_all:
  full=orjson.loads(gzip.decompress(data))['payload']['world']
  assert s==full['world']
  if seq is not None:assert full['ov_fights']==seq
  seq=full['ov_fights']
 assert len(seq)==j['rooms'] and seq[-1]['enc']==j['boss2']and seq[-1]['room']=='Boss'
 e=seq[-1]['entry']
 assert e['act']==2 and e['hp']==j['pre2'] and len(e['potions'])==j['drugs2']
 return dict(seed=s,policy=k,entry=sig(e),deck=sig(e['deck']),cards=sorted(map(sig,e['deck'])),identity=sorted(x['kind']for x in e['deck']),
  upgrades=sum(x['level']for x in e['deck']),enchants=sum(bool(x['enchantments'])for x in e['deck']),
  relics=[x[0]for x in e['relics']],counters=sig(e['native_counters']),potions=e['potions'],hp=j['in2'],pre=j['pre2'],
  maximum=e['max'],gold=e['gold'],win=j['win'],enc=j['boss2'],elite=e['elite_visits'])
def match(pair):
 a,b=pair
 u,v=entry(a),entry(b)
 assert u['enc']==v['enc'] and u['seed']==v['seed']
 diff=Counter(u['cards'])-Counter(v['cards']);extra=Counter(v['cards'])-Counter(u['cards'])
 return dict(seed=u['seed'],enc=u['enc'],base=u['win'],alt=v['win'],tag=v['win']-u['win'],
  entry=int(u['entry']==v['entry']),idDeck=int(u['identity']==v['identity']),exactDeck=int(u['deck']==v['deck']),
  sameCards=int(u['cards']==v['cards']),sameRelics=int(u['relics']==v['relics']),sameCounters=int(u['counters']==v['counters']),
  samePotions=int(u['potions']==v['potions']),diffHP=v['hp']-u['hp'],diffPre=v['pre']-u['pre'],
  diffMax=v['maximum']-u['maximum'],diffRelics=len(v['relics'])-len(u['relics']),diffGold=v['gold']-u['gold'],
  diffCards=len(v['cards'])-len(u['cards']),removals=sum(diff.values()),additions=sum(extra.values()),
  diffUpgrades=v['upgrades']-u['upgrades'],diffEnchants=v['enchants']-u['enchants'],diffPotions=len(v['potions'])-len(u['potions']))
def tasks(limit):
 plan=read(X/'protocol.json');j=roots(plan)
 for idx in range(8):
  tag='Natural'+str(idx)
  def lookup(arm):
   g=Q/'runs'/(tag+arm)
   assert read(Q/'review'/(tag+arm)/'done.json')['link']==fh(g/'data.gz')
   return {r['seed']:r['artifact']for r in read(g/'data.gz')if r['ok']}
  left=lookup('L');right=lookup('Wide');i=0
  for s,ref in left.items():
   if s not in right or not(j[s]['L']['entry2']and j[s]['Wide']['entry2']):continue
   if i>=limit:break
   yield ((s,'L',ref,j[s]['L'],i<2),(s,'Wide',right[s],j[s]['Wide'],i<2));i+=1
def summary(rows):
 out=[]
 def emit(enc,name,g):
  if not g:return
  out.append(dict(boss=enc,group=name,n=len(g),winsL=sum(v['base']for v in g),winsW=sum(v['alt']for v in g),
   gain=sum(v['tag']>0 for v in g),loss=sum(v['tag']<0 for v in g),net=sum(v['tag']for v in g),
   **{z:sum(v[z]for v in g)for z in ('entry','idDeck','sameCards','exactDeck','sameRelics','sameCounters','samePotions')},
   **{z:fmean(v[z]for v in g)for z in ('diffHP','diffPre','diffMax','diffRelics','diffGold','diffCards','removals','additions','diffUpgrades','diffEnchants','diffPotions')}))
 for enc in ['all',*sorted({v['enc']for v in rows})]:
  g=[r for r in rows if enc=='all'or r['enc']==enc]
  emit(enc,'all',g)
  for k in ['sameCards','sameRelics','samePotions']:
   emit(enc,k,[v for v in g if v[k]])
   emit(enc,'not '+k,[v for v in g if not v[k]])
  for cmp,label in [(1,'more'),(0,'equal'),(-1,'less')]:
   emit(enc,label+' HP',[v for v in g if int(v['diffHP']>0)-int(v['diffHP']<0)==cmp])
  emit(enc,'same cards and relic names',[v for v in g if v['sameCards'] and v['sameRelics']])
  emit(enc,'same visible subset',[v for v in g if v['sameCards'] and v['sameRelics']and v['sameCounters']and not v['diffHP']and not v['diffMax']and v['samePotions']])
 return out
def run(limit=768):
 rows=[];start=clock()
 with ThreadPoolExecutor(3)as pool:
  for r in pool.map(match,tasks(limit)):
   rows.append(r)
   if len(rows)%256==0:
    if not ARC:safe();assert left()>800
    print(now(),len(rows),round(clock()-start),flush=True)
 data=summary(rows)
 if limit==768:
  assert len(rows)==len(set(a['seed']for a in rows))==3788 and data[0]['net']==63
  assert data[0]['gain']==589 and data[0]['loss']==526
  write_csv('carry',data)
 print(now(),round(clock()-start,1),data[0])
if __name__=='__main__':run(*map(int,sys.argv[1:]))
