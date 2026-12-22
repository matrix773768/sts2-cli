"""Common public measurement and program widths after automatic freeze."""
from db import *
import dhuman as h,brmath as bm,brfeatures as bf
from dold import load,views
def auto():return unbind(lock('auto')['programs'])
def dictionary():
 z=auto();prog={p['id']:p for a in [z['O'],*z.values()]for p in a}
 return z,prog
def groups():
 z=auto();libs={'X':[]}
 for name,ps in z.items():
  for w in ([8,16,48,96]if name not in ['plainO','plainI','plainF','unionF','I']else [8,96]):
   for base in ['','X+']:libs[base+name+'_'+str(w)]=[p['id']for p in ps[:w]]
 for name,k in [('H0',8),('Hplus',14)]:
  for base in ['','X+']:libs[base+name+'_'+str(k)]=h.NAMES[:k]
 # Prospective diagnostic ablations, never a selection criterion.
 for j in range(14):
  libs['X+one_'+h.NAMES[j]]=[h.NAMES[j]]
  if j<8:libs['X+without_'+h.NAMES[j]]=[s for s in h.NAMES[:8]if s!=h.NAMES[j]]
 return libs
def block(vs,prog,stream='online'):
 a,t=h.measure(vs,stream)
 e=bm.Engine(vs,stream);v=[];ns=[]
 for p in prog.values():
  st=time.perf_counter_ns();v.append(e.result(p));ns.append(time.perf_counter_ns()-st)
 return np.concatenate([np.stack(v,2),a],2).astype('f'),t.astype('f'),np.array(ns)
def cache(k):
 z,progs=dictionary();v=views(k);n=len(v);stats=[];start=time.monotonic();d=load(k)
 for i in range(0,n,64):
  path=U/f'features/{k}/{i:04d}.npz'
  if not path.exists():
   t=time.perf_counter()
   a,b,ns=block(v[i:i+64],progs);s=time.perf_counter()-t
   y,w,_=block(v[i:i+64],progs,'repeat')
   assert np.array_equal(a[:,:,:96].reshape(len(a),4,-1),d['x'][i:i+64,:,714:1290],equal_nan=True)
   buf=io.BytesIO();np.savez_compressed(buf,main=a,extra=b,repeat=y,extra2=w,ns=ns,seconds=s)
   put(path,buf.getvalue())
  with np.load(path)as f:stats.append(dict(k=k,base=i,n=len(f['main']),seconds=float(f['seconds']),bytes=path.stat().st_size,hash=fh(path)))
  if not i%512:update('cache-'+k,min(n,i+64),n,start)
 tab('cache-'+k,stats);print(k,len(progs),sum(w['seconds']for w in stats),sum(w['bytes']for w in stats))
def readall(k,repeat=False):
 a=[];b=[];n=[]
 for r in readtab('cache-'+k):
  p=U/f"features/{k}/{int(r['base']):04d}.npz";assert fh(p)==r['hash']
  with np.load(p)as v:
   a.append(v['repeat'if repeat else 'main']);b.append(v['extra2'if repeat else 'extra']);n.append(v['ns'])
 return np.concatenate(a),np.concatenate(b),np.sum(n,axis=0)
def labels(progs):return [*progs,*h.NAMES[:8]]
def tensors(x,a,b,ps,mapping,mode):
 cols=[x[...,:714 if mode.startswith('X')else 42]]
 if ps:
  ids=[mapping[l]for l in ps if l in mapping]
  vec=[]
  if ids:vec.append(a[:,:,ids].reshape(len(x),4,-1))
  more=[h.NAMES.index(l)-8 for l in ps if l not in mapping]
  if more:vec.append(b[:,:,more].reshape(len(x),4,-1))
  y=np.concatenate(vec,2);cols.extend([y,np.isfinite(y)])
 return np.concatenate(cols,2).astype('f')
if __name__=='__main__':
 with job():cache(sys.argv[1])
