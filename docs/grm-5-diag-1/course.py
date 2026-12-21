"""Reproduce sampled instructions, reading existing training rows only. No optimizer."""
from core import *
def run():
 p=controller()
 def attach(name):
  m=types.ModuleType(name);sys.modules[name]=m
  f=source(name+'.py');exec(compile(f.read_bytes(),str(f),'exec'),m.__dict__);return m
 attach('world');teacher=attach('mentor')
 h=ast.parse(source('driver.py').read_text('utf8'))
 h.body=[n for n in h.body if isinstance(n,ast.FunctionDef)and n.name in ['getmemo','stream']]
 d=dict(np=np);exec(compile(h,'driver.py','exec'),d)
 scores=tables(source,'learning')
 train=[unpack(parent(f'curriculum/train{l}.gz'))for l in range(4)]
 totals=Counter();labels=Counter();pair=Counter();per=[];log=[]
 for l in (2,3):
  bank=train[l][:];n=len(bank);src=[l]*n
  for old in range(l):
   bank+=train[old][:2048//l];src+=[old]*(2048//l)
  parts=[teacher.material(bank[j:j+1024])for j in range(0,len(bank),1024)]
  mx=max(t.shape[1] for t in parts)
  memo=np.concatenate([np.pad(t,((0,0),(0,mx-t.shape[1]),(0,0)))for t in parts])
  sums=[];record=[]
  for u in range(256):
   ids,rng=d['stream'](l,u,7,n,len(bank)-n,24,.25)
   sums.append(float(ids.sum()));features,step=d['getmemo'](memo,ids,rng)
   for j,seed in enumerate(SEEDS):
    for k,idx in enumerate(ids[j]):
     a,b,sp,ctx,op=map(int,features[:,j,k]);t=src[idx];q=bank[idx][0];g,r=q[:2]
     word=p.OPS[op];last=p.OPS[a]if a<p.K else '_';prev=p.OPS[b]if b<p.K else '_'
     labels[l,seed,t,g,r,prev,last,sp,ctx,word]+=1
     pair[l,t,g,word]+=1
     totals[l,seed,t,'all']+=1;totals[l,seed,t,word]+=1
     record.append([int(idx),int(step[j,k]),op])
  for x in scores:
   if int(x['level'])==l and int(x['step'])==256 and x['arm']in ARMS:
    assert x['stream']==sig(sums)and int(x['labels'])==len(record)and float(x['ratio'])==1.0 and float(x['review'])==.25
  put(D/f'course{l}.json.gz',record)
  for seed in SEEDS:
   counts=[totals[l,seed,t,'all']for t in range(4)];assert sum(counts)==6144
   per.append(dict(level=l,seed=seed,L0=counts[0],L1=counts[1],L2=counts[2],L3=counts[3],L2min=totals[l,seed,2,'min'],L2max=totals[l,seed,2,'max']))
  u=sum(totals[l,s,2,'min']for s in SEEDS);v=sum(totals[l,s,2,'max']for s in SEEDS)
  assert (u,v)==((252,663)if l==2 else (25,75))
  print(l,u,v,flush=True)
 assert [totals[3,s,2,'min']for s in SEEDS]==[4,3,4,3,3,5,3]
 assert pair[3,3,10,'min']==733
 table('supervision',per)
 table('successors',(dict(level=l,source=t,goal=g,action=a,count=n)for (l,t,g,a),n in sorted(pair.items())))
 table('instruction-context',(dict(level=l,seed=s,source=t,goal=g,reduction=r,previous2=b,previous=a,depth=sp,context=c,action=act,count=n)for (l,s,t,g,r,b,a,sp,c,act),n in sorted(labels.items())))
if __name__=='__main__':
 with job('instruction-reconstruction'):run()
