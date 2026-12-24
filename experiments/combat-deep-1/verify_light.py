"""Standard library only. Verify all submitted bytes and cross-check admission, grouping and descriptive findings."""
import hashlib,json,gzip,csv,sys
from collections import Counter,defaultdict
from pathlib import Path
root=Path(__file__).resolve().parents[2]
doc=root/'docs/combat-deep-1'
def read(p):
 v=p.read_bytes()
 return json.loads(gzip.decompress(v) if p.suffix=='.gz' else v)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify():
 assert __debug__
 sealed=read(doc/'SEAL.json');m=doc/'MANIFEST.json';paths=read(m)
 assert sealed['light']==sha(m)and sealed['count']==len(paths)and sealed['inventory']==sha(doc/'closed.json')
 assert len({i[0]for i in paths})==len(paths)
 for k,n,h in paths:
  z=(root/k).resolve()
  assert z.is_relative_to(doc)or z.is_relative_to(root/'experiments/combat-deep-1')
  assert z.stat().st_size==n and sha(z)==h,k
 v=read(doc/'battle-order.json');index=read(doc/'fight-map.gz');supply=read(doc/'all-eligible.gz')
 eff=read(doc/'effective.json');post=read(doc/'audit.json')
 assert post['review']=='PASS' and not eff['natural']
 assert sha(doc/'protocol.json')==eff['amendment']['prior']
 assert sha(doc/'effective.json')==v['parent'] and sha(doc/'battle-order.json')==post['eligibility']
 assert len(supply)==384 and sha(doc/'all-eligible.gz')==v['eligibility']
 assert sha(doc/'fight-map.gz')==v['map']and sha(doc/'root-extra.gz')==v['extra']
 paired=read(doc/'paired.gz');fight=paired['fight'];value=paired['value'];extras=read(doc/'root-extra.gz')
 assert len(fight)==v['entries']==len(index)==1024 and len(set(map(tuple,index)))==1024
 assert len(value)==384+len(extras)==670 and len({(x['ancestor'],x['j'],x['t'])for x in value})==670
 assert len({(x['ancestor'],x['j'])for x in value})==480
 for i,z in enumerate(value):
  assert z['i']==i
  if i<384:assert z['ancestor']==i
  else:
   a,(j,k,at)=extras[i-384];assert (z['ancestor'],z['j'],z['t'])==(a,j,at)
  assert Counter((name,h)for h,arms,x in z['data']for name in arms)==Counter((name,h)for name in eff['rootArms']for h in range(8))
  assert len({x[5]for h,arms,x in z['data']})==1
 cells=defaultdict(set);tracks=Counter();freq=Counter()
 for i,((a,j),r)in enumerate(zip(index,fight)):
  assert r['i']==i and a==r['ancestor']and r['j']==j<supply[a]['kept']
  room=str(r['act'])+'.'+r['room'];assert room==supply[a]['rooms'][j]
  cells[room,r['stratum']].add(a);tracks[a]+=1
  q={arm:x for k,arms,x in r['data']for arm in arms}
  assert len(q)==5 and len({x[5]for x in q.values()})==1
  assert q['Fresh'][:8]==q['Carry'][:8]
  assert r['stratum']==supply[a]['donor']
  if r['stratum']=='P':assert q['P'][1]
  freq[a%2]+=1
 assert len(cells)==16 and {len(ids)for ids in cells.values()}=={64}
 assert len(tracks)==254 and sum(n>1 for n in tracks.values())==184
 assert freq=={0:512,1:512}
 groups=Counter(i%2 for i in tracks);totals=defaultdict(float);first=read(doc/'first-difference.gz')
 assert len(first)==3072
 for y in first:
  z=fight[y['i']];a=z['ancestor'];x={arm:r for k,arms,r in z['data']for arm in arms}
  assert a==y['ancestor']
  assert y['effect']==x[y['arm']][0]-x[y['base']][0]and y['win']==x[y['arm']][1]-x[y['base']][1]
  if y['kind']=='newEnd':assert y['baseMoves']==192
  totals[y['arm'],y['base'],y['kind']]+=y['effect']/(2*groups[a%2]*tracks[a])
 for z in csv.DictReader((doc/'first-difference.csv').read_text('utf-8-sig').splitlines()):
  if z['group']=='kind':
   assert abs(totals[z['arm'],z['base'],z['label']]-float(z['contribution']))<1e-10
 assert len(paired['risk'])==44
 for v in paired['risk']:
  assert v['first']and len(v['data'])==32 and all(t[2][1]==1 for t in v['data'])
 assert sum(y['records'] for y in read(doc/'results.json')['measurements'].values())==15590
 print('verified',len(paths),'files,',len(value),'roots,',len(fight),'fights,',len(tracks),'donors and',len(first),'path comparisons')
if __name__=='__main__':verify()
