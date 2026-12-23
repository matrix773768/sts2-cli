"""Forecast only. No allocation, eligibility database writes, job triggers or training."""
from pfbase import *
def build():
 assert not ARC and (Q/'closed.json').exists()
 r=read(X/'audit.json');z=r['steady'];n=z['n'];a=r['windows'];seal=read(X/'closed.json')
 assert z['n']==r['numerator']and n+z['unresolved']==z['issued']
 full=z['rate'];late=a[-1]['rate'];low=min(d['rate']for d in a)
 jobs=list(csv.DictReader((X/'tables/jobs.csv').read_text('utf-8-sig').splitlines()))
 audit,=[float(j['seconds'])for j in jobs if j['command']=='pfcheck steady'and j['exit']=='0']
 assert audit>0 and seal['seconds']>0
 # Independent receipt review and two full reads of every file to seal. Charge by eligible
 # counts for audit, by the larger of file and byte shares for the inventory work.
 seal_per=seal['seconds']*max(z['files']/seal['files'],z['bytes']/seal['bytes'])/n
 cost=audit/n+seal_per
 fixed=z['full']-z['seconds']+read(X/'history.json')['seconds']+900
 assert fixed>0
 free=health()['free']
 disc_allowance=6_000_000_000
 # Protect other writes, temp files and delivery. 4 KiB rounding + 1 cluster/file is
 # already charged in allocatedMax. Extra quarter also covers logs and final manifests.
 cap=max(0,free-max(110_000_000_000,100_000_000_000+6_000_000_000)-disc_allowance)
 per=z['allocatedMax']/n;adjust=1.25*per
 disk_limit=128*int(cap/adjust//128)
 v=[]
 for name,rate in [('sustained',full),('last4',late),('slowest4',low)]:
  for plan in ['pure10','nine','measured']:
   if plan=='pure10':seconds=36000
   elif plan=='nine':seconds=32400
   else:seconds=(36000-fixed)/(1+rate*cost)
   count=128*int(seconds*rate//128);limit=min(disk_limit,count)
   # With disk truncation, time released must not turn into additional authorizations.
   v.append(dict(panel=name,scenario=plan,rate=rate,clock_capacity=count,production_seconds=seconds,reserve_seconds=36000-seconds,
     disk_limit=disk_limit,new_qualified=limit,cumulative=32768+limit,bytes_budget=math.ceil(limit*adjust),
     projected_processing=limit/rate,projected_close=fixed+limit*cost,expected_issued=math.ceil(limit*z['issued']/n)))
 table(X/'tables/capacity.csv',v)
 spec=dict(authorization=False,at=now(),available=free,allocated_per_k=per*1000,actual_per_k=z['bytes']*1000/n,
  measured_sustained=full,late=late,worst=low,raw_budget=cap,overhead=disc_allowance,margin=1.25,
  per_world=adjust,disk_limit=disk_limit,review_wall=audit,seal_wall=seal['seconds'],seal_s_per_quali=seal_per,
  historical_recheck=read(X/'history.json')['seconds'],fixed=fixed,close_s_per_quali=cost,new_this_task=0)
 put(X/'capacity.json',spec)
 print(spec)
 for x in v:print(x['panel'],x['scenario'],round(x['production_seconds']),x['clock_capacity'],x['new_qualified'],x['cumulative'])
if __name__=='__main__':build()
