"""Materialize process ledger from explicit job receipts after all jobs have exited."""
from base import *
def run():
 events=log('events');out=[];begin={};fail=[]
 for h in events:
  jobname=h['job']
  if 'start'in h:begin[jobname,h['start']['pid']]=h['start'];continue
  pid=h['end']['pid'];p=begin.pop((jobname,pid))
  if h['issue']:fail.append(jobname)
  out.append(dict(job=jobname,pid=pid,start=p['at'],end=h['end']['at'],seconds=h['seconds'],process_cpu=h['cpu'],
   peak=h['end']['peak'],free=h['end']['disk'],outcome='error'if h['issue']else 'ok',message=h['issue']))
 assert not begin
 table('jobs',sorted(out,key=lambda o:o['start']))
 t=sorted(log('measure'),key=lambda a:a['at'])
 signed0={p.stem:codecheck(p.stem)['at']for p in X.glob('*.sha256')}
 rows=[dict(name='authority',at=START.isoformat())]+[dict(name=k,at=v)for k,v in signed0.items()]
 rows+= [dict(name=k,at=js(k+'.json')['at'])for k in ('roles-main','generic-main','judged-main','unblind','roles-replay','generic-cold')]
 for row in rows:row['minutes']=(datetime.datetime.fromisoformat(row['at'])-START).total_seconds()/60
 table('timeline',sorted(rows,key=lambda r:r['at']))
 print(now(),len(out),fail,len(t),signed0)
if __name__=='__main__':run()
