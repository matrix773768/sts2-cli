from brbase import *
from brdata import rows,source
def observe(r):
 a=source(r);w=a['world']
 z=[];act=1;region=w['rows'][0]['ov_pre']['region']
 for f in w['settled']:
  for t,b in f['cs']:
   if 'enemies'not in b:continue
   ns=[e['attack']for e in b['enemies']if e['hp']>0]
   if ns and all(x is None or isinstance(x,list)and len(x)==2 for x in ns):
    z.append([act,region,f['room'],f['enc'],sum(math.prod(x) for x in ns if x),f['entry']-f['hp'],int(not f['win']),f['entry_step'],r['seed']])
  if f['room']=='Boss':act+=1
 return z
def main(k):
 d=defaultdict(list)
 with ProcessPoolExecutor(3)as pp:
  for rows0 in pp.map(observe,rows(k),chunksize=12):
   for r in rows0:d['/'.join(map(str,r[:3]))].append(r)
 table={};records=[]
 for key,rr in sorted(d.items()):
  obs={(r[8],r[7]):r for r in rr}
  table[key]=dict(n=len(rr),fights=len(obs),meanPressure=float(np.mean([r[4]for r in rr])),q75=float(np.quantile([r[4]for r in rr],.75)),meanLoss=float(np.mean([r[5]for r in obs.values()])),deaths=sum(r[6]for r in obs.values()),enemies=Counter(r[3]for r in obs.values()))
  records.append(dict(stratum=key,**table[key]))
 put(U/f'pressure/{k}.gz',d);put(X/f'pressure-{k}.json',table);tab('pressure-'+k,records)
 print(len(d),sum(map(len,d.values())))
if __name__=='__main__':
 with job():main(sys.argv[1])
