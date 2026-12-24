"""Freeze once, using only engineering and development data. No promotion or model fitting."""
from pobase import *
import tgread,tgsupply,tgtrial,tgpairs,statistics
def offer():
 v=[]
 for a in ('pilot','extra','mechanisms'):
  v.extend(read(Q/'panel'/a/'options.gz'))
 ranked=sorted(v,key=lambda z:sig([ZIPHASH,z['seed'],z['j'],z['at']]))
 chosen=[];seen=set();cnt=Counter()
 def add(z,n):
  if z['public']in seen:return False
  z['stratum']=n;seen.add(z['public']);chosen.append(z);cnt[n]+=1
  return True
 def take(n,count,allow):
  ids=set()
  for z in ranked:
   if cnt[n]>=count:break
   if z['seed']not in ids and allow(z) and add(z,n):ids.add(z['seed'])
 # Include engineering roots, including their diagnostic shifts in disjoint domains.
 for n,z,*_ in read(Q/'paired/test2/cases.gz'):add(z,'pilot')
 take('millipede',40,lambda z:z['enc'].startswith('DECIM') and z['timing'])
 take('facing',30,lambda z:z['enc'].startswith('KAISER')and (z['hasSplit']or 'back'in z['proposed']))
 for name,k in [('gardener','PHANTASMAL'),('parasite','PHROG')]:
  take(name,48,lambda z:z['enc'].startswith(k)and not z['foundKill']and z['hasSplit'])
  take(name+'Timing',20,lambda z:z['enc'].startswith(k)and z['timing'])
 take('return',48,lambda z:'back'in z['proposed'])
 take('pure',60,lambda z:'pureF'in z['proposed']or z['hasSplit']and z['proposed']['split']['line']==z['proposed']['focus']['line'])
 take('changed',62,lambda z:z['changed']and z['same'])
 take('pricing',24,lambda z:z['paid']['quote']is not None and z['barrier'])
 take('setup',50,lambda z:not z['foundKill']and z['hasSplit'])
 take('delay',34,lambda z:z['timing'])
 for z in ranked:
  if len(chosen)>=464:break
  if z['changed']or z['hasSplit']:add(z,'supplement')
 chosen=chosen[:464];assert len(chosen)==464
 j=list(range(len(chosen)))
 def rank(k,z):
  if z['stratum']=='pilot':return 5
  q=z['proposed']
  return (0 if z['enc'].startswith('DECIM')and z['timing']else 1 if 'back'in q and z['changed']else 2 if not z['foundKill']and 'pureF'in q else 3,sig(['priority',k]))
 def pick(domain,n):
  seq=sorted([i for i in j if chosen[i]['stratum']!='pilot'],key=lambda k:rank(k,chosen[k]));buf=[];c=Counter()
  for i in seq:
   z=chosen[i];k=z['stratum'];buf.append((c[k],i));c[k]+=1
  return [p[1]for p in sorted(buf,key=lambda y:(y[0],rank(y[1],chosen[y[1]])))[:n]]
 return dict(cases=chosen,actual=j,head=[k for k in j if len(set([chosen[k]['paid']['lead']]+[x['path'][0]for x in chosen[k]['proposed'].values()]))>1][:48],
  key8=pick('key8',64),key32=pick('key32',12))
def run(*_):
 assert not (Q/'trials/confirm').exists()
 tags=['pilot','timing','assign','extra','mechanisms'];timing=read(Q/'read/timing.gz')
 archive=[]
 for t in tags:
  z=read(X/f'check-{t}.json')
  assert z['passed']==z['rows'] and z['reader']==fh(HERE/'tgread.py')
  resolve(z['index'],Q);resolve(z['raw'],Q)
 assert len(read(Q/'fixed/cold1/fixed.json'))==7
 for t in ['test2','test3']:
  p=Q/'paired'/t
  for r in read(p/'results.gz'):
   z=read(resolve(r[-1],p));a=tgread.row(z['i'],z['j'],'P',z)
   assert a['ok']
   archive.append([t,r,a['proof'],a['tape']])
 put(Q/'checks/mini.gz',archive);assert read(Q/'checks/mini.gz')==archive
 assert len(archive)==22
 report=read(Q/'trials/timing/done.json');dose=report['n']/report['seconds']
 cpu={k:statistics.fmean(r['cpu']for r in timing if r['arm']==k)for k in ('P','F','F1')}
 assert all(.9<=v/cpu['P']<=1.1 for v in cpu.values())
 a=read(X/'scan-lock.json');assert a==read(Q/'supply/scan-lock.json')
 from od_ids import canon
 rows=read(Q/'supply/scan/rows.gz');assert len(rows)==1200 and a['previous']==fh(PD/'roster.gz')
 for (i,s,j,_,ref),(i0,u)in zip(rows,a['pool'],strict=True):assert i==i0 and s==ref[0] and canon(s)==u
 used=[r for r in rows if r[2]];assert len(used)>=1024
 z=used[:1024];indices=[[r[0],r[2]]for r in z];names=[canon(x[1])for x in z]
 test=[canon(tgsupply.ds().record(i)['seed'])for i in (29854,31001,27011)]
 def keys(d):return {q[k] for q in d for k in ['seed','low32']}
 assert not keys(names)&keys(test)and len(keys(names))==2048
 banned=[]
 for f in (PD/'roster.gz',P1D/'roster.gz',ZD/'roster.gz',Y/'registry.gz'):
  for ls in read(f)['worlds'].values():banned.extend(ls)
 assert not keys(banned)&keys(names)
 assert not any(u[0] in (29854,31001,27011)for u in indices)
 if (X/'third-list.json').exists():assert not keys(names)&keys([canon(e['seed'])for e in read(X/'third-list.json')['matches']])
 size=report['bytes']/report['n'];n=sum(len(js)*3 for _,js in indices)
 plan=offer()
 count={k:sum(len(tgpairs.nominate(plan['cases'][i],k))for i in plan[k])*({'key8':8,'key32':32}.get(k,1))for k in ['actual','head','key8','key32']}
 assert len(plan['key8'])==64 and set(plan['key32'])<=set(plan['key8'])
 reserve=math.ceil((n+sum(count.values()))*size*3+1.5e9);host=check(reserve)
 scripts={f.name:fh(f)for f in HERE.iterdir() if f.suffix in ['.py','.rs']and f.name not in ('third_index.py','tier.py','census.py')}
 put(Q/'local-lock.gz',plan)
 put(X/'local-summary.json',dict(plan=bind(Q/'local-lock.gz',Q),counts=count,domains={k:len(v)for k,v in plan.items()},strata=Counter(v['stratum']for v in plan['cases']),
   reserve=48,selection='Public prefixes and blind plan proposals only. Distinct keys indexed by seed, entry, public hash, domain, ordinal. Safety and selection independent of confirmation outcomes.'))
 put(X/'roster.gz',dict(worlds=dict(screen=[canon(t[1])for t in rows],confirm=names,probes=test),prior=fh(PD/'roster.gz'),source=fh(X/'scan-lock.json'),use='All excluded from DEEP'))
 lock=dict(at=now(),tier='L',base=HEAD,model=PARENT,workers=8,arms=['P','F','F1'],ids=indices,entries=n//3,n=n,
  costs=dict(ancestors=32,complete=report,perSecond=dose,cpu=cpu,expectedSeconds=n/dose,bytesPerTrial=size,provision=reserve,resources=host),
  cap=192,pricing='W-safe unchanged. No hard prefilter in P=U. End-to-end CPU includes independent proof and all quotes. If residual exceeds 10% report cost curve only.',
  build=fh(Q/'build/f2/por.exe'),verifier=fh(Q/'build/key2/verify.exe'),scripts=scripts,rootSelection=bind(X/'roster.gz',X),scan=bind(Q/'supply/scan/rows.gz',Q),caseLock=fh(X/'local-summary.json'),
  criteria='First 1024 eligible OD1 suffix in frozen scan order. Opening has >=2 living enemies. All entrances, no policy or win filter. Cyclic alternating arms. P=U. Primary paired F1 minus P terminal HP (death 0) and ratio mean process CPU. Secondary F1-F, F-P; wins, potions, native steps, quotes, fallback and latencies. No noninferiority criterion.',
  proof='All step commitments and B/C/additional keys as P. Independent quotes at seed, natural offset + physical step. FULL only. Unknowns remain unresolved; no replacements. Bounds HP [0,maxHP], win [0,1].',
  analysis='Within donor equal mean over predefined multi-target entrances then equal donors. Paired complete cases; bound unresolved separately retaining denominator. Report delta of means and ratio of means. Cluster bootstrap sampling donors with replacement; empirical percentiles. C only vs C on shared public prefixes, score gaps <=0.001/0.25/1/3. Terminal victories separate. Auxiliary strata descriptive.',
  bootstrap=dict(draws=10000,seed=24122651,interval=[.025,.975],rng='numpy default_rng'),devOnly='464 local diagnostic roots, 48 reserved for historical act 3; original suffix and independent 8+32 diagnostic keys distinct. No DEEP evidence.',
  armCosts='End-to-end CPU includes all combat requests and verification. Fixed thread, alternating order, 8 processes, only nominal 192 cap per decision. No retuning.')
 put(X/'protocol.json',lock);put(Q/'protocol.json',lock)
 print(now(),len(z),n,count,round(n/dose),reserve,fh(X/'protocol.json'))
