"""A pure decision process for symbolic arms. Reads only exposed nine-field prompts and frozen models."""
from learn import *
from workload import *
def explain(m,mode,s):
 word=[];control=[];miss=[];raw=[]
 if m is None:return word,control,miss,raw
 if mode=='BS':
  g,r,o,d,f=s;scope=o,d,f
  if (scope,(g,r))in m.exceptions:raw=m.exceptions[scope,(g,r)]
  elif scope in m.trees:control=B.infer(m.trees[scope],(g,r),miss)
 elif mode=='T':control=B.infer(m.tree,s,miss)
 else:
  name,key=B.fields(s,mode)
  if name in m.ids:
   j=m.ids[name];word=m.words.get(j,())
   control=B.infer(m.tree,key,miss)
  if s in m.exceptions:raw=m.exceptions[s]
 return word,control,miss,raw
def propose(archive,mode,name,signatures):
 m=loadmodel(archive,name,mode);train=archive['index'][name]['prefix']
 sigs={tuple(s) for s,c,n in train};words={tuple(c)for s,c,n in train}
 ans=[]
 for s in signatures:
  c,path=delivery(m,s)
  w,t,miss,exception=explain(m,mode,s)
  ans.append([c,path,int(s in sigs),int(B.canon(c)in words),w,t,miss,exception])
 return ans
def write(cold=False):
 code=freeze_id();start=time.perf_counter();todo=list(workloads(True))
 result={};archives=[readfit(s)for s in SEEDS]
 for i,spec in enumerate(todo):
  panel,l,u,k,effect=spec;name=key(l,u)
  prompts=calls(panel,effect,True)
  assert all(len(q)==9 and all(type(t)==int for t in q) for q in prompts)
  basis=sigs(prompts);answers={}
  for arm in SYM:
   rows=[propose(a,arm,name,basis)for a in archives]
   answers[arm]=rows
  path=D/'submit'/(jobkey(spec)+'.gz')
  content=raw(dict(freeze=code,shape=len(prompts),requests=basis,answers=answers))
  if cold:
   assert content==gzip.decompress(path.read_bytes())
   h=fh(path)
  else:h=put(path,content)
  result[jobkey(spec)]=h
  if (i+1)%40==0 or i+1==len(todo):
   progress('recall' if cold else 'propose',i+1,len(todo),time.perf_counter()-start,'propose.py')
 f='submissions.json'
 if cold:assert result==js(f)
 else:put(f,result)
if __name__=='__main__':
 cold='cold'in sys.argv
 with job('propose-cold'if cold else 'propose'):write(cold)
