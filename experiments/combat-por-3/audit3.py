"""Offline final acceptance. This parent runs only after the last Windows job drains."""
from bills import *
import recount,patch3,roster
def credentials():
 output=subprocess.check_output([sys.executable,'-B','-X','utf8',str(HERE/'auditkeys.py')],cwd=HERE)
 return orjson.loads(output.split(b'world-check ')[-1])
def after():
 check();verify()
 v=credentials()
 meter=meters(True);assert len(meter)==len(list((Q/'meter').glob('*.jsonl')))
 assert not any(v['active']for v in meter)
 assert read(U/'build.json')['binary']==read(X/'identity.json')['producer']
 assert read(X/'identity.json')['formal']==read(R/'configs/rep-outer-official.json')
 assert (PQ/'closed.json').read_bytes()==(PD/'closed.json').read_bytes() and (TD/'closed.json').read_bytes()==(TARGET/'closed.json').read_bytes()
 assert fh(U/'snapshots/n32768.gz')==read(PD/'audit.json')['history']
 assert len(read(Q/'fixed/a2/fixed.json'))==7 and read(Q/'fixed/base/fixed.json')==read(Q/'fixed/a2/fixed.json')
 assert len(read(Q/'fixed/base/cold.json'))==len(read(Q/'fixed/a2/cold.json'))==5
 assert read(Q/'fixed/base/cold.json')==read(Q/'fixed/a2/cold.json')
 assert sum(r[3]for r in read(Q/'test/a2/result.json'))==125
 summary=read(Q/'summary.json')
 for key,h in summary['proof'].items():assert fh(X/key)==h,key
 cold=read(X/'cold.json');src=Q/'cold'/summary['condition']
 for r in cold['rows']:assert fh(src/(r['path']+'.br'))==r['sha']
 cfg=read(X/'protocol.json');assert fh(src/'cases.json')==fh(X/'case-data.json')
 assert fh(Q/'shadow'/summary['trace']/'done.json')==fh(X/'shadow.json')
 for tag in DEV+['roots','fights','Droot','Dfight']:
  y=Q/'runs'/tag;plan=read(y/'plan.json')
  if tag not in DEV:assert plan['protocol']==fh(X/'protocol.json')
  for p in (y/'row').glob('*.json'):
   r=read(p);assert r['plan']==fh(y/'plan.json') and fh(y/'private'/(p.stem+'.br'))==r['digest']
 tests=recount.main()
 conf=read(X/'results.json');checked={k:dict(samples=w.get('samples',0),passed=w.get('submitted',0),refused=w.get('rejected',0),agent=w['combat'],external=w['outside'],n=w['raw'])for k,w in conf['proof'].items()}
 assert all(not x['agent']for k,x in checked.items()if k!='Dfight')
 stats=dict(active_after=sum(x['active']for x in meter),jobs=len(meter),measuredCPU=sum(x['cpu']for x in meter),
    peak=max(x['peak']for x in meter),freeLow=min(x['free']for x in meter),ramLow=min(x['ram']for x in meter),ac=min(x['ac']for x in meter),
    read=sum(x['read']for x in meter),write=sum(x['writes']for x in meter),nonzero=[x['argv']for x in meter if x['exit']])
 assert stats['freeLow']>100e9 and stats['ac']==1
 return dict(review='PASS',recount=tests,prior=v,history=fh(U/'snapshots/n32768.gz'),results=fh(X/'results.json'),jobs=stats,proof=checked,
   negative=cfg['negative'],cold=conf['cold'],at=now(),elapsed=elapsed(),resources=health()),meter
def main():
 assert not ARC
 with writer():
  audit,m=after();table(X/'jobs.csv',m)
  put(X/'audit.json',audit);put(Q/'audit.json',audit)
  print(audit['jobs'],now())
if __name__=='__main__':main()
