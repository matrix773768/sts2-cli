"""Independent aggregation of audit_answers traces, with lexicographic case identifiers and whole environments."""
from review import *
from audit_answers import AA,BB
sys.path.insert(0,str(H/'kit'))
import paired
def alternative(n):
 stream=np.random.default_rng(820242)
 hist=np.zeros((10000,n),dtype='i4')
 for i in range(10000):hist[i]=np.bincount(stream.integers(n,size=n),minlength=n)
 return hist
def check_all():
 assert fh('scored.json')==js('unblind.json')['scored']
 tags=[('test','strong','standard'),('test','weak','weak'),('deep','strong','B')]
 per=[];counts=[];effects=readtab('effects');rates=readtab('rates');subsets=readtab('paired-layers');seeds=readtab('paired-seeds')
 start=time.monotonic()
 for label,panel,tag in tags:
  deep=label=='deep';arms=BB if deep else AA
  ledger=js('verify-'+label+'-'+panel+'.json')['hashes']
  names=ids(label);n=len(names);weight=alternative(n)
  streams=[];observed=[];records=[]
  for c in names:
   f=path('proof/'+panel,c);assert fh(f)==ledger[c]
   scored=D/'scores'/panel/(c+'.gz');assert fh(scored)==js('scored.json')['hashes'][c+'@'+panel]
   rawrows=unpack(scored);case=load(path('public',c))['id']
   truth=load(path('private',c))
   a=load(f);b=a['proof']
   streams.append(b);records.append(a['counts'])
   for i,row in enumerate(rawrows):
    j,k=divmod(i,len(arms));assert (row['m'],row['case'],row['gold'],row['env'])==(arms[k],str(case[j]),truth['gold'][j],c)
    assert [row[k0] for k0 in ['first','selected','ok','layer','form']]==b[j,k,:5].tolist()
   observed.append(case)
  records=np.sum(records,axis=0)
  counts.append(dict(panel=tag,rows=records[0],calls=records[1],different=records[2],changed_layer=records[3]))
  z=np.stack(streams);first=z[:,:,:,0];y=z[:,:,:,2];layer=z[:,:,0,3]
  def hits(m,k):
   return ((y[:,:,arms.index(m)]>0)&(first[:,:,arms.index(m)]<=k)).astype(int)
  def group(m):
   return [m] if m in arms else [name for name in arms if name.startswith(m)]
  for r in rates:
   if r['panel']!=tag:continue
   k=int(r['k']);mask=(layer==int(r['layer']))if r['layer']!='all'else np.ones_like(layer,bool)
   total=sum(hits(m,k)[mask].sum()for m in group(r['arm']))
   assert total==int(r['hit'])and mask.sum()*len(group(r['arm']))==int(r['n'])
   assert int(r['hit'])+int(r['false_match'])+int(r['miss'])==int(r['n'])
   assert total/int(r['n'])==float(r['rate'])
  for r in effects+subsets+seeds:
   if r['panel']!=tag:continue
   k=int(r['k']);a=group(r['arm']);d=group(r['relative'])
   if len(a)!=len(d):d=d*len(a)
   part=list(zip(a,d))
   if 'identity'in r and not deep:part=[part[(9461,15991,38327,78691,99233).index(int(r['identity']))]]
   p=(layer==int(r['layer']))if 'layer'in r else np.ones_like(layer,bool)
   ties=Counter();diff=np.zeros(n,'i8')
   for m,h in part:
    u,v=hits(m,k),hits(h,k)
    diff+=((u-v)*p).sum(1)
    cell=np.bincount((2*u[p]+v[p]).ravel(),minlength=4)
    for j,t in enumerate(cell):ties[j]+=int(t)
   den=int(p[0].sum())*len(part)
   assert (p.sum(1)==p[0].sum()).all()
   assert [int(r[x])for x in ('gain','loss','first','second','n')]==[ties[2],ties[1],ties[2]+ties[3],ties[1]+ties[3],den*n]
   result=sorted((weight@diff).tolist())
   sample=[paired.quantile(result,f)*100/(n*den)for f in (.025,.975)]
   leave=[(sum(diff)-x)*100/(den*(n-1))for x in diff]
   assert np.allclose([sum(diff)*100/(n*den),*sample,min(leave),max(leave)],[float(r[x])for x in ('pp','low','high','min_drop','max_drop')],rtol=0,atol=1.e-10)
  if tag=='standard':
   for j in range(5):
    rows=[(c,int(layer[h,w]),str(cid),m,str(int(val)))for m in ('R','A'+str(j))for h,(c,cases,scores)in enumerate(zip(names,observed,hits(m,32)))for w,(cid,val)in enumerate(zip(cases,scores))]
    p=paired.paired(rows,'R','A'+str(j),64,48)
    r=next(t for t in seeds if t['panel']==tag and t['relative']=='R'and t['identity']==str((9461,15991,38327,78691,99233)[j]))
    assert p['cells']['01']==int(r['gain']) and p['cells']['10']==int(r['loss'])
    per.append(p)
  progress('verify-count',len(counts),3,start,'second.py')
 put('second.json',dict(at=now(),verification=table('proof',counts),single_seed_kit=per,rows=len(effects+subsets+seeds),rates=len(rates),estimator=fh('unblind.json')))
 print(counts)
if __name__=='__main__':
 with job('independent-pairs'):check_all()
