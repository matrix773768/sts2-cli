"""Forward-only tensors from whitelisted observations. No query envelope, action IDs or policy scores."""
from brbase import *
from brmath import Engine,VERSION
NAMES=['win','loss','death','response','endpoint']
COMMON=14;WIDE=224;DIM=32
def token(t,m):
 return int(hashlib.blake2b(raw(t),digest_size=8,person=b'BRG1').hexdigest(),16)%m
def pressure(v,table):
 p=v['pre'];key=f"{p['act']}/{p['region']}"
 return [table.get(key+'/'+room,{}).get('meanPressure',0)/40 for room in ['Weak','Normal','Elite','Boss']]
def context(v,table):
 p=v['pre'];s=v['states'][3];h=np.zeros((4,COMMON+24+4))
 for j,d in enumerate(v['states']):
  h[j,:COMMON]=[p['act']-1,v['progress'],p['hp']/100,p['max']/100,p['gold']/500,len(p['potions'])/4,p['belt']/4,p['monster_visits']/10,p['elite_visits']/4,float(j==3),d['hp']/100,d['max']/100,d['gold']/500,(d['gold']-s['gold'])/50]
 h[:,COMMON+token(p['boss'],16)]=1;h[:,COMMON+16+token(p['region'],8)]=1
 h[:,-4:]=pressure(v,table)
 return h
def rawdeck(p):
 z=np.zeros(WIDE)
 for c in p['deck']:
  z[token(c['kind'],128)]+=1;z[128+token([c['kind'],c['level'],c['enchantments']],48)]+=1
  z[208+token(c['card_type'],6)]+=1
  z[214:]+=[c['cost'],c['base_cost'],c['level'],c['block'],c['damage'],c['replay'],len(c['enchantments']),len(c['variables']),c['keywords']!='None',1]
 for k,n,b in p['native_counters']:
  z[176+token(k,32)]+=int(b);z[176+token((k,'counter' if n is not None else 'missing'),32)]+=(n*.2 if n is not None else 1.)
 return z
def original(v):
 p=rawdeck(v['pre']);a=np.stack([rawdeck(d)for d in v['states']])
 return np.concatenate([np.broadcast_to(p,a.shape),a,a-a[3]],1)
def battle(t):
 y=np.zeros(DIM,dtype=np.float32)
 y[0]=float(t['hp']=='actual')
 y[1+['ordinary','elite','boss'].index(t['room'])]=1
 y[4+token(t['enc'],DIM-4)]=1
 return y
def gather(views,progs,table,mode='M',stream='online',cache=True):
 b=len(views);w=len(progs);common=np.stack([context(v,table)for v in views])
 orig=np.stack([original(v)for v in views]) if mode!='Phi'else np.zeros((b,4,3*WIDE))
 terms=np.zeros((b,4,w*12));stats=None
 if mode!='X':
  e=Engine(views,stream,cache)
  a=np.stack([e.result(p)for p in progs],axis=2).reshape(b,4,-1)
  terms=np.concatenate([a,np.isfinite(a)],axis=-1);stats=e.stats()
 return np.concatenate([common,orig,terms],axis=-1).astype(np.float32),stats
def mask(x,arm):
 w=COMMON+28;d=w+WIDE*3
 if arm=='Phi':x[...,w:d]=0
 if arm=='X':x[...,d:]=0
 return x
def scale(x):
 counts=np.isfinite(x).sum((0,1)).clip(1)
 mu=np.nansum(x.astype(float),axis=(0,1))/counts
 sd=np.sqrt(np.nansum((x-mu)**2,axis=(0,1))/counts)
 return mu.astype('f'),np.where(sd>1e-4,sd,1.).astype('f')
def normalize(x,stats):
 mu,sd=stats
 return np.nan_to_num(((x-mu)/sd).clip(-6,6),nan=0).astype(np.float32)
def fingerprint(p):return sig([sorted(map(sig,p['deck'])),sorted(map(sig,p['native_counters']))])
def compress(y):
 # Four-channel summary for cheap proposal scoring. Keep impact and conditions distinct.
 a=y[:,:,[1,2,5]];m=np.isfinite(a)
 return np.concatenate([np.where(m,a,np.nan),m[:,:,[1]]],axis=2)
def center(a):return a-a.mean(1,keepdims=True)
