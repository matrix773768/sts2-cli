from base2 import *
def replay():
 import arena3
 v=read(sorted((U/'incidents').glob('2021133029-*.json'))[0])['args'];assert v==['race/stable',2021133029,'R',None]
 arena3.boot('stable')
 try:r=arena3.launch(v);print(r)
 except Exception:
  bridge=arena3.ww.lab.bridge
  p=bridge.work/'stderr'
  print(p,p.stat().st_size,p.read_bytes()[:270]);put(U/'repro.log',p.read_bytes());raise
if __name__=='__main__':
 with job():replay()
