from pobase import *
import pohost
def main():
 with writer():
  check(2e9)
  assert git('rev-parse','HEAD')==HEAD and not (Q/'identity.json').exists()
  p=read(PD/'identity.json');pins={k:v for k,v in p['pins'].items() if not k.startswith('COMBAT-POR-2/')}
  assert (PD/'closed.json').read_bytes()==(PQ/'closed.json').read_bytes()
  assert read(PQ/'plans/AF.json')['arms']['Safe']==PARENT
  assert read(PD/'protocol.json')['build']==read(PQ/'plans/AF.json')['binary']
  assert git('rev-parse','HEAD^')==TGHEAD and git('rev-parse','HEAD^^')==POR2 and read(PD/'protocol.json')['head']==git('rev-parse','HEAD^^^')=='7198eac69289f4825ff58cc9900f1e78d18eb89d'
  assert fh(U/'snapshots/n32768.gz')==read(PD/'audit.json')['history']
  assert read(TD/'closed.json')==read(TARGET/'closed.json') and read(TD/'audit.json')['review']=='PASS'
  assert read(TD/'protocol.json')['model']==PARENT
  assert (TD/'closed.json').read_bytes()==(TARGET/'closed.json').read_bytes()
  for n,b,h in read(TD/'MANIFEST.json'):
   assert (R/n).stat().st_size==b
   pins[(R/n).relative_to(W).as_posix()]=h
  for f in [TD/'SEAL.json',TD/'MANIFEST.json',TARGET/'closed.json',TARGET/'inventory.json.gz',PQ/'inventory.json.gz']:
   pins[f.relative_to(W).as_posix()]=fh(f)
  for n in (X/'handoff/SHA256SUMS.txt').read_text('utf8').splitlines():
   h,k=n.split('  ');assert fh(X/'handoff'/k)==h
  for n,b,h in read(PD/'MANIFEST.json'):
   assert (R/n).stat().st_size==b
   pins[(R/n).relative_to(W).as_posix()]=h
  assert read(P3D/'closed.json')==read(P3Q/'closed.json')
  assert fh(P3D/'deep-exclude.gz')=='85f03579b8b7c9097b51dcd746569602433fdbd358d72541f4bd8f3208380a79'
  for n,b,h in read(P3D/'MANIFEST.json'):
   assert (R/n).stat().st_size==b
   pins[(R/n).relative_to(W).as_posix()]=h
  for f in [P3D/'SEAL.json',P3D/'MANIFEST.json',P3Q/'closed.json',P3Q/'inventory.json.gz']:
   pins[f.relative_to(W).as_posix()]=fh(f)
  for k in ['p10','faultTrace']:
   m=P1Q/'build'/k/'meta.json'
   resolve(read(m)['binary'],A)
   for f in [m,m.parent/'por.exe']:
    pins[f.relative_to(W).as_posix()]=fh(f)
  for f in [PD/'MANIFEST.json',PD/'SEAL.json',PQ/'closed.json',PQ/'identity.json',src.parent/'meta.json',src.parent/'por.exe',GUARD.parent/'pin.json',U/'snapshots/n32768.gz',Y/'partitions.json',P1D/'MANIFEST.json',P1Q/'closed.json',P1Q/'identity.json',Z/'closed.json',Z/'identity.json',ZD/'roster.gz',T/'tmp/occupied.bits',Y/'registry.gz',V/'build.json',U/'build.json',*list((X/'handoff').rglob('*'))]:
   if f.is_file():pins[f.relative_to(W).as_posix()]=fh(f)
  for n,h in pins.items():assert fh(W/n)==h,n
  assert p['producer']==read(U/'build.json')['binary'] and p['formal']==read(R/'configs/rep-outer-official.json')
  z=dict(zip=ZIPHASH,head=HEAD,host=health(),machine=pohost.topology(),started=START,deadline=None,created=now(),pins=pins,kind='engineering only. no formal dispatch',formal=p['formal'],battle=p['battle'],producer=p['producer'],gate={'ac':1,'ram':3900000000,'allocate':70250000000,'floor':70000000000})
  h=put(X/'identity.json',z);assert h==put(Q/'identity.json',z)
  put(Q/'identity.sha256',h)
  event('init',identity=h)
  progress('isolate',identity=h)
  print(verify())
def run():
 d=read(PQ/'closed.json')
 files=load(d['inventory'],PQ)
 def line(t):
  f,n,h=t;p=PQ/f;assert p.stat().st_size==n and fh(p)==h,f
 with ThreadPoolExecutor(5)as pool:
  for j in range(0,len(files),3072):
   list(pool.map(line,files[j:j+3072]));check()
 assert len(files)==d['files'] and sum(x[1]for x in files)==d['bytes']
 for k,h in read(src.parent/'meta.json')['spec'].items():assert fh(src/k)==h
 for k,h in read(GUARD.parent/'pin.json')['new'].items():assert fh(GUARD/k)==h
 put(X/'source.json',dict(at=now(),source=d['inventory'],files=len(files),bytes=d['bytes'],P=PARENT,executable=fh(src.parent/'por.exe'),af=fh(PQ/'plans/AF.json'),ap=fh(PQ/'plans/AP.json'),raw=fh(PQ/'identity.json')))
 d=read(TARGET/'closed.json')
 files=load(d['inventory'],TARGET)
 def again(t):
  f,n,h=t;p=TARGET/f;assert p.stat().st_size==n and fh(p)==h,f
 with ThreadPoolExecutor(5)as pool:
  for j in range(0,len(files),3072):
   list(pool.map(again,files[j:j+3072]));check()
 assert len(files)==d['files'] and sum(x[1]for x in files)==d['bytes']
 put(X/'target.json',dict(at=now(),head=TGHEAD,files=len(files),bytes=d['bytes'],exclusion=fh(TD/'deep-exclude.gz')))
 d=read(P3Q/'closed.json')
 files=load(d['inventory'],P3Q)
 for f,n,h in files:assert (P3Q/f).stat().st_size==n and fh(P3Q/f)==h,f
 assert len(files)==d['files'] and sum(x[1]for x in files)==d['bytes']
 put(X/'por3.json',dict(at=now(),head=HEAD,files=len(files),bytes=d['bytes'],exclusion=fh(P3D/'deep-exclude.gz')))
 print('verified',len(files),now())
if __name__=='__main__':main()
