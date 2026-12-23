"""Independent observation of an actual tape. This interface never accepts a new action."""
from foundation import *
from multiprocessing.util import Finalize
def open_reader():
 global channel
 record=read(U/'observer.json');exe=resolve(record['binary'])
 assert fh(HERE/'tape.rs')==record['source']and record['parent']==fh(V/'build.json')
 channel=subprocess.Popen([exe],stdin=subprocess.PIPE,stdout=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
 Finalize(None,close_reader,exitpriority=30)
def close_reader():
 channel.stdin.close();channel.wait(15);channel.stdout.close()
def observe(a,hands=False):
 w=a['world']
 if not globals().get('channel'):open_reader()
 channel.stdin.write(raw(dict(seed=a['seed'],tape=w['tape'],hands=hands))+b'\n')
 channel.stdin.flush()
 y=orjson.loads(channel.stdout.readline())
 assert y and y['fp']==w['hash']and y['end']==w['ov_end']and y['death']==(a['status']=='Death'),a['seed']
 assert y['entries']==w['od_entries']
 for v,r in zip(y['rows'],w['rows'],strict=True):
  assert (v['t'],v['actions'],v['offers'],v['mask'])==(r['step'],r['menu'],r['offers'],r['mask'])
  if hands:assert v['pre']==r['ov_pre']and v['post']==r['ov_post']
 if hands:
  t={x[0]:(x[6],x[7])for x in y['hands']}
  for f in w['settled']:
   for i,k,label in f['actions']:assert t[i]==(k,label)
  assert len(t)+len(w['rows'])==len(w['tape'])
 return y
def frozen():
 global net,Family,packed,torch,batch
 sys.path.insert(0,str(R/'engine/ActOne'))
 import torch
 from features import Family,batch
 from network import Value,packed
 torch.set_num_threads(1)
 path=check(read(R/'configs/rep-battle-official.json')['outside']['card_rewards'])
 net=Value()
 net.load_state_dict(torch.load(path,map_location='cpu',weights_only=False)['model'])
 net.requires_grad_(False).eval()
def forward(items):
 with torch.inference_mode():return net(*packed(items,'cpu')).sigmoid().numpy()
def cross(a):
 if 'net'not in globals():frozen()
 w=a['world'];f=Family(w['cards'],w['maps'])
 opt=[];menus=[]
 for r in w['rows']:
  if not r['opts']:continue
  ids=[i for i,m in enumerate(r['menu'])if i!=r['mask']and m.startswith('PickCardReward')]
  assert ids and r['ov']['kind']=='card' and r['action']==r['ov']['base']in ids
  menus.append((len(opt),ids,r))
  opt.extend((f,f.state(r['opts'][i]))for i in ids)
 if not opt:return [0,0,0]
 f.finish();n=0
 probs=[v for i in range(0,len(opt),96)for v in forward(opt[i:i+96])]
 for j,ids,r in menus:
  import numpy as np
  x=probs[j:j+len(ids)]
  assert np.isfinite(x).all()
  if ids[int(np.argmax(x))]!=r['action']:
   z=forward(opt[j:j+len(ids)]);n+=1
   assert ids[int(np.argmax(z))]==r['action'],(a['seed'],r['step'],ids,r['action'],z)
 return [len(menus),len(opt),n]
if __name__=='__main__':
 for p in sorted((U/'pilot').glob('*.gz')):
  a=read(p);y=observe(a,True);x=cross(a);print(p.name,len(y['hands']),x)
