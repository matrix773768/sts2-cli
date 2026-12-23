"""Independent exchange audit. Enumerate every two-direction total reversal, not just favorable anecdotes."""
from audit2 import chunk
from base2 import *
def review():
 f=lock('exchange');v=unbind(f['refs']);assert f['donors']==fh(U/'donors.gz')
 rows=readtab('worlds-exchange')
 panels=read(U/'donors.gz');cost=Counter();obs=[];g=defaultdict(list)
 start=time.monotonic()
 files=sorted((U/'accepted/exchange').glob('*.gz'))
 for p in files:
  z,out=chunk(p);obs+=out;cost.update(z)
 assert len(obs)==len(rows)==len(v)
 cases=[]
 for j,(r,u,x)in enumerate(zip(v,rows,obs,strict=True)):
  s,edits,l,d,a,b,h,k=x;item=panels[r['pair']]['items'][j%2]
  assert s==int(u['seed'])==item['seed']==r['ref']['seed'] and edits==[int(u['step'])] and h==u['hashA']and k==u['hashB']
  assert str(l['clear2'])==u['home']and str(d['clear2'])==u['away']
  assert item['chosen']==u['own']and item['other']==u['donor']and sorted(item['cards'])==sorted(r['cards'])
  g[r['pair']].append((l['clear2'],d['clear2'],item))
 acc=Counter();total=Counter()
 for i,records in g.items():
  assert len(records)==2;match=records[0][-1];alt=records[1][-1]
  assert sorted(match['cards'])==sorted(alt['cards'])and match['chosen']==alt['other']and match['other']==alt['chosen']
  if any('?'in r[:2]for r in records):continue
  d=sum(a-b for a,b,_ in records);flip=sum(x['swap']==x['other']for a,b,x in records)
  for part in ('all','act'+str(panels[i]['act']),'flips'+str(flip)):
   acc[part]+=d;total[part]+=1
  if abs(d)==2:cases.append(dict(pair=i,act=panels[i]['act'],net=d,flips=flip,rows=[dict(home=a,away=b,**x)for a,b,x in records]))
 rawstats=read(X/'exchange-summary.json')
 for k,h in rawstats.items():assert h['net']==acc[k]and h['known']==total[k]
 put(X/'examples.json',cases)
 put(X/'audit-exchange.json',dict(n=len(v),clusters=total,net=acc,cost=cost,hash=sig(obs)))
 print(cost,len(cases),time.monotonic()-start)
if __name__=='__main__':
 with job():review()
