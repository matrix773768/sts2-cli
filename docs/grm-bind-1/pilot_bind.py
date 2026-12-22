"""Timed development fixture, disjoint from examinations. Uses actual GRM-4 Batch."""
from execute import *
def run():
 start=time.perf_counter();p=engine(True);worlds=world();teach=teacher(p)
 r=random.Random(8744101);measures=[];allrows=[];demo=[]
 for l in range(6):
  rows=[worlds.random_question(r,l,i)for i in range(512)]
  allrows.extend(rows);demo.extend((q,teach.program(q,i%2))for i,(q,w,y)in enumerate(rows))
  preds=[teach.program(q)for q,w,y in rows]
  out=symbolic(p,bare(rows),preds,64);assert correct(p,out,rows).all()
 for mode in SYM:
  t=time.perf_counter();model=B.fit(demo,mode)
  dt=time.perf_counter()-t
  t=time.perf_counter()
  z=symbolic(p,bare(allrows),[model.predict(q)[0] for q,w,y in allrows],64)
  measures.append(dict(mode=mode,n=len(allrows),fit=dt,elapsed=time.perf_counter()-t))
 for a in NN:
  net=loadnet(p,a,5,8192)
  for axis,sub in [('general',allrows[:1536]),('advanced',allrows[-1024:])]:
   t=time.perf_counter();v=neural(p,net,bare(sub),64)
   measures.append(dict(mode=a,n=7*len(sub),panel=axis,elapsed=time.perf_counter()-t))
   assert np.array_equal((v['ops']>=0).sum(-1),v['cost'][:,:,4])
  net=loadnet(p,a,3,256)
  z=neural(p,net,bare(dataset('retro3')[:128]),64)
  q=get_np(parent(f'test/{a}/curve/3_256_retro3_64.npz'))
  for k in ('answer','status','used','cost'):assert np.array_equal(q[k],z[k]),k
 rows=bare(allrows[512:517]);ops=[[],[0,46],[5,46],[3,10,46],[10,46]]
 z=symbolic(p,rows,ops,64);assert z['status'].tolist()==[9,4,1,0,3]
 assert (symbolic(p,rows,ops,0)['status']==[9,1,1,1,3]).all()
 assert symbolic(p,rows,ops,64,'disabled')['status'][3]==5
 print(measures)
 put('pilot-measured.json',dict(seed=8744101,records=put(D/'prep/pilot.gz',allrows),measures=measures,script=fh('pilot_bind.py'),executor=fh('execute.py'),health=safety(),seconds=time.perf_counter()-start))
 progress('pilot',len(allrows),len(allrows),time.perf_counter()-start,'freeze full tier')
if __name__=='__main__':
 with job('native-pilot'):run()
