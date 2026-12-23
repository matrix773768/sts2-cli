"""Fixed capacity, allocation and registration before the first final game."""
from base2 import *
def register(name,start,n,e,l,stride,batch,w,r,a):
 final=name=='confirm';pool='final'if final else 'pilot'
 assert not (X/'confirm.json').exists()and snap()==read(X/'baseline.json')
 if final:
  assert start==0 and not (U/'race/confirm').exists()and not (X/'confirm-summary.json').exists()
  assert (X/'audit-practice.json').is_file()and (X/'audit-contrasts.json').is_file()
  assert read(X/'practice-summary.json')['clear2']['assigned']>=24
  assert left()>2200 and n%256==0 and w<=12
 seeds=[q['seed']for q in registry()['worlds'][pool][start:start+n]]
 assert len(set(seeds))==n
 f='trial2.py choice2.py rolling2.py audit2.py readout2.py arena2.py arena3.py arena4.py pilot2.py safety2.py base2.py rules2.py extra2.py legacy2.py menus2.py handoff2.py arrange2.py stable.json card.json wide.json streams.json baseline.json'
 if final:f+=' CONFIRM.md capacity-final.json'
 tag(name,dict(at=now(),name=name,early=e,late=l,pool=pool,arm='R',start=start,n=n,order=sig(seeds),
  files=files(f),primary='clear2',unit='start',control='P2 no changes',stride=stride,batch=batch,workers=w,readers=r,rotation=a,reserve=1250,
  unknown='known pairs for estimate, plus adversarial bounds over all assigned starts. No replacement.',protected=health(),remaining=left()))
 print(name,n,e,l,now(),fh(X/(name+'.json')))
if __name__=='__main__':
 with job():
  name,start,n,e,l,*rest=sys.argv[1:]
  register(name,int(start),int(n),e,l,*map(int,rest))
