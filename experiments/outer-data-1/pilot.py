from collector import *
def run():
 a=ids('pilot');assert len(a)==64
 seen=[]
 for j in [0,32]:
  p=U/'engineering'/f'part{j}.gz';seeds=a[j:j+32]
  if not p.exists():
   start=safe();t=time.time()
   with ProcessPoolExecutor(8,initializer=boot)as prod,ProcessPoolExecutor(2,initializer=boot_proof)as pr:
    jobs={prod.submit(collect,('pilot',s)):i for i,s in enumerate(seeds)}
    refs=[None]*32;checks=refs.copy()
    for f in as_completed(jobs):
     i=jobs[f];r=refs[i]=f.result();assert r and r[0]==seeds[i]
     checks[i]=pr.submit(proof,r)
    mid=time.time()-t;rs=[f.result()for f in checks]
   verify_pins()
   put(p,dict(refs=refs,checks=rs,start=start,mid=mid,elapsed=time.time()-t,end=safe()))
  z=read(p);assert [r[0]for r in z['refs']]==seeds
  for r,c in zip(z['refs'],z['checks'],strict=True):
   assert r[3]==c['hash']==fh(U/r[2])
  print('pilot',j,z['mid'],z['elapsed'],now())
  seen.extend(z['refs'])
 p=U/'engineering/formal.json'
 if not p.exists():put(p,replay_seeds(seen))
 print('formal',len(read(p)),now())
