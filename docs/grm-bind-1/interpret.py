"""Explanatory post-hoc decomposition and compact, independently recountable side masks."""
from judge import *
from learn import readfit,loadmodel,lesson,supports
from arithmetic import fields,signature
from scalar import columns
from collections import defaultdict
def tokens(c):return ' '.join('X' if k in (1000,-10)else B.OPS[k]for k in c)
def votes():
 out=[];accepted=[]
 for seed in SEEDS:
  fit=readfit(seed)
  for j,item in enumerate(stagekeys(True)):
   m=loadmodel(fit,item,'B0')
   prefix=fit['index'][item]['prefix']
   frames=defaultdict(Counter);examples=defaultdict(set)
   for a,c,n in prefix:
    name,control=B.fields(tuple(a),'B0')
    t=B.compress(m.words,(m.ids[name],-1,-1)+control,tuple(c))
    frames[control][t]+=n;examples[control,t].add(a[0])
   for r in (1,2):
    key=(r,0,0)
    winner=B.infer(m.tree,key)
    assert winner==B.majority(frames[key])
    for code,f in frames[key].most_common():
     out.append(dict(seed=seed,stage=j,key=item,r=r,template=tokens(code),count=f,win=int(code==winner),goals=','.join(map(str,sorted(examples[key,code])))))
   b=loadmodel(fit,item,'BS')
   tree=b.trees[0,0,0]
   assert list(tree['I'])==[0] and list(tree['J'])==[1]
   for g in (6,8,18):
    left=B.infer(tree['left'],(g,))
    for r in (1,2):
     right=B.infer(tree['right'],(r,))
     prog=B.infer(tree,(g,r))
     assert prog==left+right[1:] and prog==b.predict([g,r,-1,0,0,0,0,0,0])[0]
     assert all(tuple(a)!=(g,r,0,0,0) and tuple(c)!=prog for a,c,n in prefix)
     accepted.append(dict(seed=seed,stage=j,g=g,r=r,body=tokens(left),rule=tokens(right),program=tokens(prog)))
 table('template-votes',out);table('bindings',accepted)
def examples():
 rows=earned('primary');source=lesson(2)
 subset=[0,2,5];reports={}
 for ancestor in subset:
  start=4*ancestor;row=rows[start];g,r=row[0][:2];ref={}
  for label,goal,red in [('value',g,3),('reduction',5,r)]:
   idx,story=next((i,z)for i,z in enumerate(source)if z[0][:2]==[goal,red])
   ref[label]=dict(train_index=idx,prompt=story[0],code=tokens(story[1]))
  reports[ancestor]=dict(ancestor=ancestor,rows=rows[start:start+4],facts=[columns(z[1])for z in rows[start:start+4]],lesson=ref,observed=[])
 for kind in ['symbol','DH','DV']:
  roster=routing(kind)
  for j,label in enumerate(stagekeys(kind=='symbol')):
   l,u=map(int,label.split('-'));spec=('primary',l,u,64,'clean')
   for m,a,z in bundle(kind,spec,roster,True):
    for ancestor in subset:
     start=ancestor*4;take=slice(start,start+4)
     x=z[0];programs=[tokens([k for k in row if k>=0])for row in x['ops'][take]]
     reports[ancestor]['observed'].append(dict(arm=m,stage=j,seed=SEEDS[0],answer=x['answer'][take].tolist(),status=x['status'][take].tolist(),operations=programs,paid=x['cost'][take,0].tolist(),right=a[0,take].tolist()))
 put('examples.json',reports)
def masks():
 out={};pc=[]
 for kind in [*NN,'symbol']:
  roster=routing(kind)
  for spec in workloads(kind=='symbol'):
   name,l,u,k,e=spec
   path=scored_file(kind,spec);data=decode(path)
   for m,x in data.items():
    if name in ('primary','prior','prior32'):
     record=jobkey(spec)+'@'+m
     out[record]=np.packbits(x,axis=1,bitorder='little').tobytes().hex()
    pc.append(dict(arm=m,request=jobkey(spec),n=x.size,hit=int(x.sum()),record=path.relative_to(D).as_posix(),sha=fh(path)))
 put('four-sides.json.gz',out)
 table('score-index',pc)
def higher():
 out=[]
 for g in (15,16,17):
  rows=earned(f'high{g}');r=supports(g)
  f=get_np(D/f'vault/high{g}.npz')
  assert fh(D/f'vault/high{g}.npz')==next(x['proof']for x in readtab('expressibility')if int(x['g'])==g)
  for n in (1,4):
   for a in range(n):
    c=r[a][1]
    # Each public prompt has the same signature and is within the same all-world proof.
    assert all(signature(q)==signature(r[a][0])for q,w,y in rows)
    assert all(B.canon(c)==B.canon(tuple(row[:step]))for row,step in zip(f['ops'],f['cost'][:,4]))
    assert np.all(f['status']==0)
    out.append(dict(g=g,n=n,demo=a,applicable=len(rows),code=tokens(c),normalized=tokens(B.canon(c))))
 table('applicable',out)
def historical():
 def parent_rows(k):return list(csv.DictReader(verified('tables/'+k+'.csv').read_text('utf-8-sig').splitlines()))
 old=parent_rows('transfer');gold=parent_rows('primary-curve');done=[]
 for m in NN:
  for p in TRANSFER:
   r=next(t for t in old if t['arm']==m and t['panel']==p and t['budget']=='64')
   x=next(t for t in readtab('points')if t['panel']==p and t['arm']==m)
   assert (x['hit'],x['n'])==(r['correct'],r['total'])
   done.append(dict(arm=m,panel=p,hit=x['hit'],n=x['n'],unit='row'))
  for i,t in enumerate(z for z in readtab('curves')if z['arm']==m):
   x=next(a for a in gold if a['arm']==m and a['level']==t['level']and a['step']==t['dose']and a['K']=='64')
   assert t['prior32']==x['good4'] and t['prior_n']==x['n4']
   done.append(dict(arm=m,panel='prior32-'+str(i),hit=x['good4'],n=x['n4'],unit='group'))
 table('prior-verified',done)
def cost():
 t=readtab('training');d=readtab('alignment');r=[]
 for m in SYM:
  for name,z in [('standard',[x for x in t if x['regular']=='1']),('first_only',[x for x in t if x['regular']=='0'and int(x['topic'])<6]),('challenge',[x for x in t if int(x['topic'])>5]),('transport',d)]:
   group=[x for x in z if x['arm']==m]
   r.append(dict(arm=m,group=name,models=len(group),prefix_volume=sum(int(x['roots'])for x in group),ops_volume=sum(int(x['labels'])for x in group),seconds=sum(float(x['seconds'])for x in group)))
 table('training-cost',r)
if __name__=='__main__':
 with job('explain'):
  for fn in (votes,examples,masks,higher,historical,cost):fn()
