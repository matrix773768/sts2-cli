"""Set the one confirmation identity and capacity using only completed development receipts."""
from base2 import *
import arrange2
def freeze():
 assert not (X/'confirm.json').exists()
 for k in ['audit-credit.json','tables/context.csv','audit-repeatpilot.json','tables/credit.csv','audit-contrasts.json','audit-events.json','CONFIRM.md']:assert (X/k).is_file()
 assert read(X/'audit-repeatpilot.json')['cost']['reader_files']==56
 for p in X.glob('*.sha256'):lock(p.stem)
 a=log('progress')
 def rate(s):
  q=next(z for z in reversed(a)if z['task']==s)
  assert q['i']==q['n']
  return q['i']/q['seconds']
 measured={k:rate(k)for k in ['card','replicate','rerun','credit','opportunities']}
 c=readtab('worlds-card')
 diff=sum(int(v['changed'])>0 for v in c)/len(c)
 stride=16
 factor=1+diff+(1-diff)/stride
 rate0=min(measured.values())/factor
 # Allow for pairing inside a worker, public scoring on L, rotation, a raw parser and slower tails.
 conservative=.895*rate0
 closeout=2130
 dose=min(16384,int((left()-closeout)*conservative/256)*256)
 assert 4096<=dose<=16384
 cfg=dict(measured=measured,at=now(),left=left(),closeout=closeout,rate=rate0,conservative=conservative,extra_fraction=.105,
   physical_per_pair=factor,changed=diff,stride=stride,n=dose,files=files('freeze2.py shared2.py recount2.py endpoint2.py cost2.py CREDIT.md RECHECK.md'))
 put(X/'capacity-final.json',cfg)
 print(cfg)
 arrange2.register('confirm',0,dose,'card','off',stride,96,10,2,1152)
def check():
 assert lock('confirm')['n']==read(X/'capacity-final.json')['n']
 for f,h in read(X/'capacity-final.json')['files'].items():assert fh((HERE if f.endswith('.py')else X)/f)==h
 print(fh(X/'confirm.json'))
if __name__=='__main__':
 with job():
  if sys.argv[1]=='lock':freeze()
  check()
