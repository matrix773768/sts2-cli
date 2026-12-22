"""Precommitted primary estimator. Four sides per ancestor, shared seed block, eight strata."""
from judge import *
def panel4():
 truth=earned('primary')
 assert len(truth)==8192
 groups=[tuple(q[:2]) for q,w,y in truth[::4]]
 assert len(set(groups))==6
 for j,(g,r)in enumerate(groups):
  assert g==[8,18,6,8][j%4]and r==1+(j//4)%2
 return groups
def series():
 out={}
 for kind in (*NN,'symbol'):
  roster=routing(kind)
  for spec in workloads(kind=='symbol'):
   panel,l,u,k,effect=spec
   if panel not in ('primary','prior32','prior'):continue
   for mode,x,_ in bundle(kind,spec,roster):
    masks=x.reshape(7,-1,4)
    z=masks.all(2)
    out[mode,panel,l,u,k,effect]=z
 return out
def both(z,a,b):
 assert a.shape==b.shape
 return dict(n=a.size,pre=int(a.sum()),post=int(b.sum()),keep=int((a&b).sum()),lost=int((a&~b).sum()),gained=int((~a&b).sum()),neither=int((~a&~b).sum()),conditional=float(b[a].mean())if a.any()else 'NA',**z)
def stages(y,m,panel='primary'):
 return [y[m,panel,l,256 if l==3 and j==256 else (TRAIN[l] if m in SYM else j),64,'clean'] for l,j in STAGES]
def measure(a,b,groups):
 before,after=a[-1],b[-1];change=after.astype(int)-before
 g=np.random.default_rng(933401)
 totals=np.zeros(5000,np.int64)
 for k in range(8):
  part=change[:,k::8].sum(axis=0)
  ids=g.integers(256,size=(5000,256))
  totals+=part[ids].sum(axis=1)
 lo,hi=np.quantile(totals/change.size,[.025,.975])
 omitted={str(k):float(change[:,[s!=k for s in groups]].mean())for k in sorted(set(groups))}
 seeds=change.mean(1).tolist()
 return both(dict(delta=float(change.mean()),lo=float(lo),hi=float(hi),omit=omitted,seeds=seeds),before,after)
def main():
 code=freeze_id()
 assert not Path('reveal.json').exists()
 for k in (*NN,'symbol'):
  z=js('verified-'+k+'.json')
  assert z['file']==fh('answers-'+k+'.json') and js('scored-'+k+'.json')['freeze']==code
 assert js('verification.json')['freeze']==code
 groups=panel4();wave=series()
 values={m:stages(wave,m)for m in (*NN,*SYM)}
 changes=[];curves=[];budget=[];seeds=[];history=[];strata=[]
 for m,track in values.items():
  for j,(l,u)in enumerate(STAGES):
   a=track[j];old=stages(wave,m,'prior32')[j]
   curves.append(dict(arm=m,level=l,dose=256 if j==1 else (TRAIN[l]if m in SYM else u),n=a.size,hit=int(a.sum()),rate=a.mean(),prior32=int(old.sum()),prior_n=old.size))
   for i,s in enumerate(SEEDS):seeds.append(dict(arm=m,seed=s,stage=j,n=2048,hit=int(a[i].sum())))
   for k in range(8):
    b=a[:,k::8];strata.append(dict(arm=m,stage=j,stratum=k,g=groups[k][0],r=groups[k][1],n=b.size,hit=int(b.sum())))
  for i,j in [(0,1),(1,2),(2,3),(3,4),(0,4)]:
   a,b=track[i],track[j]
   for k,s in list(enumerate(SEEDS))+[(-1,'all')]:
    changes.append(both(dict(arm=m,seed=s,start=i,end=j),a if k<0 else a[k],b if k<0 else b[k]))
  codes=np.stack(track).astype(int)
  labels=(codes*(2**np.arange(4,-1,-1))[:,None,None]).sum(0)
  for pattern,n in enumerate(np.bincount(labels.ravel(),minlength=32)):
   history.append(dict(arm=m,pattern=f'{pattern:05b}',n=int(n)))
  for k in (*BUDGET, 'twin'):
   x=wave[m,'primary',5,TRAIN[5]if m in SYM else STEPS[5],k if k!='twin'else 64,'clean'if k!='twin'else k]
   budget.append(dict(arm=m,budget=k,hit=x.sum(),n=x.size,rate=x.mean()))
 proofs={k:table(k,v)for k,v in [('retention',changes),('paired-seeds',seeds),('curves',curves),('budgets',budget),('patterns',history),('layers',strata)]}
 result=dict(at=now(),freeze=code,primary=measure(values['DH'],values['B0'],groups),secondary=measure(values['T'],values['BS'],groups),tables=proofs,unresolved=0)
 print(put('reveal.json',result),result['primary'],result['secondary'])
if __name__=='__main__':
 with job('unseal'):main()
