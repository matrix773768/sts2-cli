from pobase import *
import pohost
def main():
 with writer():
  check(20e9)
  assert git('rev-parse','HEAD')==HEAD and not (Q/'identity.json').exists()
  p=read(Z/'identity.json');pins=p['pins'].copy()
  for n in (X/'handoff/SHA256SUMS').read_text('utf8').splitlines():
   h,k=n.split('  ');assert fh(X/'handoff'/k)==h
  for f in [Z/'closed.json',Z/'identity.json',ZD/'roster.gz',T/'tmp/occupied.bits',Y/'registry.gz',V/'build.json',U/'build.json',*list((X/'handoff').rglob('*'))]:
   if f.is_file():pins[f.relative_to(W).as_posix()]=fh(f)
  for n,h in pins.items():assert fh(W/n)==h,n
  assert p['producer']==read(U/'build.json')['binary'] and p['formal']==read(R/'configs/rep-outer-official.json')
  z=dict(zip=ZIPHASH,head=HEAD,host=health(),machine=pohost.topology(),started=START,deadline='2026-12-24T10:14:00+08:00',created=now(),pins=pins,kind='engineering only. no formal dispatch',formal=p['formal'],battle=p['battle'],producer=p['producer'],gate={'ac':1,'ram':3900000000,'allocate':110000000000,'floor':100000000000})
  h=put(X/'identity.json',z);assert h==put(Q/'identity.json',z)
  put(Q/'identity.sha256',h)
  event('init',identity=h)
  progress('isolate',identity=h)
  print(verify())
if __name__=='__main__':main()
