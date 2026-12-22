"""Fresh exam issuer. Has no access to fitted controllers or old permanent challenges."""
from execute import *
def witness(g,reverse=False):
 # Compare candidate A and B at a zero target using equal denominators and integer totals.
 def output(power,extra=False,guard=False):
  word=('amount +power act *' if power else 'amount act *')+' sumSubset cost sumSubset '
  word+=('<=energy+1' if extra else '<=energy')
  if guard:word+=' level respond * sumSubset >=guard and'
  return word+' where'
 if g==15:
  x=[output(b,guard=True)+' maxGroup >=threshold mean'for b in (1,0)]
  y=' '.join(x)+' -'
 elif g==16:
  x=[output(0,extra=True),output(1)]
  y=' '.join(v+' maxGroup >=threshold sum'for v in x)+' sign'
 else:
  assert g==17
  x=[output(b)+' dup maxA sum swap maxB sum -'for b in (1,0)]
  y=' '.join(x)+' sign'
 if reverse:y=y.replace('amount act *','act amount *').replace('level respond *','respond level *')
 return [B.OPS.index(k)for k in y.split()+['return']]
def identity(w):return sha(raw(sorted(w)))
def disclose(p,key,rows):
 # Calls carry only (q, w). Hidden data are kept in the executor, never passed to Bind.
 folder=D/'call'
 return dict(n=len(rows),public=put(folder/(key+'.gz'),bare(rows)),
    queries=put(D/'prompts'/(key+'.gz'),[q for q,w,y in rows]),truth=put(D/'vault'/(key+'.gz'),rows))
def preexisting(visit):
 split=js(verified('split.json'))
 for l in range(6):
  for k in ('train','dev','retro'):
   name=k+str(l);rows=dataset(name)
   assert sha(raw([identity(w) for q,w,y in rows]))==split[name]['ancestor']
   visit(name,rows)
 for k in ['primary']+TRANSFER:visit(k,dataset(k))
 for k in ('new','grid'):
  visit('diag_'+k,unpack(verified(k+'.json.gz',SD,True)))
 u=world();r=random.Random(160337091)
 visit('kit_probe',[u.random_question(r,l,j)for l in range(6)for j in range(128)])
 visit('kit_lesson',[u.random_question(r,l,j)for l in range(6)for j in range(256)])
 visit('local_probe',unpack(D/'prep/pilot.gz'))
def issue():
 plan=codecheck('plan')
 assert fh(D/'prep/random.key')==plan['key']
 key=(D/'prep/random.key').read_bytes()
 rng=lambda label:random.Random(int.from_bytes(hashlib.sha256(key+label.encode()).digest(),'big'))
 p=engine();u=world();start=time.perf_counter()
 seen=set();summary=[];panels={};support={};skips=[]
 def register(name,rows):
  index=[identity(w)for q,w,y in rows];old=len(seen);seen.update(index)
  summary.append(dict(panel=name,records=len(rows),unique=len(set(index)),added=len(seen)-old,ordered_digest=sha(raw(index))))
  if name=='primary' or name in TRANSFER or name.startswith(('dev','retro')):
   name='prior' if name=='primary' else name
   if name.startswith('retro'):rows=rows[:128]
   panels[name]=disclose(p,name,rows)
 preexisting(register)
 advance=len(seen)
 progress('generate',1,5,time.perf_counter()-start,'issue.py')
 # Confirm all three families are representable on separate training examples before generating exam questions.
 def high(g,i,r,support=False):
  size=(4 if support else (3 if i%4==0 else 5)+(2 if g==17 else 0))
  w=u.draw(r,size)
  q=[g,6,-1,r.randint(1,4),0 if g==17 else r.randint(5,28),1 if i%4==0 else r.randint(1,4),0,2,r.randint(1,5) if g==15 else 0]
  return u.record(q,w)
 def newhigh(g,n,train):
  out=[];r=rng(f'high/{g}/'+('support' if train else 'test'));ids=set()
  for i in range(n):
   while True:
    row=high(g,i,r,train);h=identity(row[1])
    if h not in seen and h not in ids:break
   out.append(row);ids.add(h)
  return out
 def certify(g,z):
  paths=[witness(g,i%2) for i in range(len(z))]
  v=symbolic(p,bare(z),paths,64)
  assert correct(p,v,z).all()
  assert np.max(v['cost'][:,0])<=64 and max(map(len,paths))<=128
  return v,paths
 for g in range(15,18):
  z=newhigh(g,4,True)
  name=f'support{g}';register(name,z)
  v,paths=certify(g,z)
  put(D/'vault'/(name+'.gz'),z)
  support[str(g)]=put(D/'lessonX'/(name+'.gz'),[(row[0],c)for row,c in zip(z,paths)])
 rows=[];slots=[];prior=len(seen)
 for i in range(2048):
  r=rng('primary/%d'%i)
  while True:
   group,s=u.primary(i,r)
   hs={identity(w)for q,w,y in group}
   if len(hs)==4 and hs.isdisjoint(seen):break
   skips.append(i)
  rows.extend(group);slots.append(s);seen.update(hs)
 assert len(seen)-prior==8192
 a=hint(p,bare(rows),64)
 assert all(rows[i][0]==rows[i^1][0] and (rows[i][2]!=rows[i^1][2])==(i%4<2)for i in range(len(rows)))
 panels['primary']=disclose(p,'primary',rows)
 primaryroots=sha(raw([identity(w)for q,w,y in rows]))
 map_hash=put(D/'vault/slots.gz',slots)
 progress('generate',2,5,time.perf_counter()-start,'issue.py')
 cert=[]
 for g in range(15,18):
  z=newhigh(g,plan['higher'],False)
  name=f'high{g}';register(name,z)
  v,paths=certify(g,z)
  panels[name]=disclose(p,name,z)
  cert.append(dict(g=g,n=len(z),known=int(correct(p,v,z).sum()),min_read=int(min(v['cost'][:,0])),max_read=int(max(v['cost'][:,0])),steps=max(map(len,paths)),support_hash=support[str(g)],proof=save_np(D/'vault'/(name+'.npz'),**v)))
  progress('generate',g-12,5,time.perf_counter()-start,'issue.py')
 reg=table('exclusion',summary)
 assert len(seen)==advance+8192+3*516
 put('issued.json',dict(generator=fh('issue.py'),plan=fh('plan.json'),panels=panels,support=support,exclusion=reg,excluded=advance,eligible=len(seen),rejected=skips,primary=primaryroots,visible=a,slots=map_hash,proof=table('expressibility',cert)))
 print('accepted counts',len(rows),len(seen),len(skips),len(panels))
if __name__=='__main__':
 with job('fixture'):issue()
