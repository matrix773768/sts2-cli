"""Rebuild the sampled exposure of the two old learners, no optimizer or model import."""
from learn import *
def build_ledger():
 start=time.perf_counter();info={};lines=[];states=[]
 assert verified('driver.py')and verified('train5.py')and verified('mentor.py')
 source=[packed(lesson(l))for l in range(6)]
 for arm in NN:
  logs=unpack(parent(f'train/{arm}/log.gz'))
  examples=[set()for _ in SEEDS];seen=[set()for _ in SEEDS];teacher=[set()for _ in SEEDS];positions=[set()for _ in SEEDS]
  def snapshot(l,u):
   out=[];info[f'{arm}-{l}-{u}']=out
   for j,s in enumerate(SEEDS):
    out.append(dict(drawn=sorted(seen[j]),instruction=sorted(teacher[j])))
    states.append(dict(arm=arm,level=l,u=u,seed=s,roots=len(examples[j]),signatures=len(seen[j]),labels_unique=len(positions[j]),supervised_signatures=len(teacher[j])))
  for item in logs:
   l=item['level'];u=item['u'];b=item['block'][0];first=b['first'];n=TRAIN[l]
   if not first:
    snapshot(l,0)
    rows=list(source[l]);roots=[(l,i)for i in range(n)]
    for i in range(l):
     rows.extend(source[i][:2048//l]);roots.extend((i,k)for k in range(2048//l))
    keylist=[(s,c)for s,c,r in rows]
    sizes=np.array([len(r)for s,c,r in rows])
   prior=len(rows)-n
   autonomous=np.random.default_rng(73201+l*1000+first).permutation(256)>=round(256*b['ratio'])
   assert autonomous.sum()==b['autonomous_updates'] and (~autonomous).sum()*7*24==b['labels']
   indexes=[];active=[]
   for at in range(first,u):
    rng=np.random.default_rng(5410221+l*100000+at)
    ids=rng.integers(n,size=(7,24))
    if prior:
     k=int(24*b['review']);ids[:,-k:]=n+rng.integers(prior,size=(7,k))
    indexes.append(ids)
    if not autonomous[at-first]:active.append((ids,(rng.random(ids.shape)*sizes[ids]).astype(int)))
   assert sha(raw(np.array(indexes).sum((1,2)).astype(float).tolist()))==b['stream']
   for j in range(7):
    indices=np.unique(np.array(indexes)[:,j]).tolist()
    examples[j].update(roots[a]for a in indices)
    seen[j].update(keylist[a]for a in indices)
   for ids,idx in active:
    for j,r in enumerate(ids.tolist()):
     teacher[j].update(keylist[a]for a in r)
     positions[j].update((roots[a],i)for a,i in zip(r,idx[j].tolist()))
   snapshot(l,u)
   check=item['check']
   lines.append(dict(arm=arm,level=l,u=u,roots_pool=len(rows),review=b['review'],supervised=256-int(autonomous.sum()),autonomous=autonomous.sum(),all_seed_labels=b['labels'],full_program_labels=0,all_seed_self_rollouts=2*24*7*autonomous.sum(),vm_steps=b['vm_steps'],seconds=b['seconds'],rate=check['rate'],min_class=min(check['partial']),hash=b['stream']))
  progress('exposures',NN.index(arm)+1,2,time.perf_counter()-start,'history.py')
 put('history.json',dict(path=put(D/'draws.gz',info),step=table('old-training',lines),seen=table('old-sampled',states),driver=fh(verified('driver.py')),base=fh(verified('base5.py')),teacher=fh(verified('mentor.py'))))
if __name__=='__main__':
 with job('history'):build_ledger()
