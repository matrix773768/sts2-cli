"""Use the sealed v2 planning-order correction in isolated processes, with unchanged controllers."""
from brbase import *
import brplay
V1=brplay.boot
def init(mode):
 import order9
 assert order9.binaries()==lock('streams')['engines']
 order9.active();order9.install_world()
 V1(mode)
def enable():
 z=lock('combat')
 for k in ['retry','matched']:unbind(z[k])
 assert fh(B/'native/order-v2/world/rep22_act2_1.exe')==z['producer']
 brplay.boot=init
def record():
 a=read(U/'repaired.json');x=read(U/a['ref'][2])
 assert x['verified'] and x['verification']=='FULL'and a['task'][1:]==[x['seed'],x['arm'],x['forced']]
 existing=sorted(p.relative_to(U).as_posix()for p in (U/'branch/fit').rglob('*.gz'))
 target=U/a['task'][0]/f"{x['seed']}-L.gz"
 assert not target.exists()
 put(U/'pre-v2.gz',existing)
 tag('combat',dict(trigger='2021135738 at 169 option 2. Legacy planning terminal failed. Retry identical assignment and proof on certified BV9 order-v2.',before=bind(U/'pre-v2.gz'),v1worlds=len(existing),retry=bind(U/'repaired.json'),matched=bind(U/'v2-parity.json'),producer=fh(B/'native/order-v2/world/rep22_act2_1.exe'),proof=fh(B/'native/order-v2/accepted.json'),cut=now(),scope='remaining research worlds incl all held-out arms; no change to P2/Legacy, no rewriting accepted files',files=files('brv2.py')))
 # Re-run the failed identity at the original path. The separate witness is compared below.
def main():
 action=sys.argv[1]
 if action=='record':record();return
 enable()
 if action=='branch':
  from brdata import launch,compile_set
  for k in sys.argv[2:]:
   launch(k)
   if k=='fit':
    a=read(U/'repaired.json');x=read(U/a['ref'][2]);y=read(U/a['task'][0]/f"{x['seed']}-L.gz")
    assert x['world']['tape']==y['world']['tape']and x['signature']==y['signature']
   compile_set(k)
 elif action=='live':
  from brlive import live
  live('fit',1024,int(sys.argv[2]))
 elif action=='collect':
  from brconfirm import collect
  collect(sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))
 else:raise ValueError(action)
if __name__=='__main__':
 with job():main()
