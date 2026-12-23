"""R1/R2/R3 paired evaluation at the originally chosen checkpoints."""
from refbase import *
from metrics_ref import menus,boot,ci,assemble
def evaluate():
 proof=read(Z/'B/frozen.json')
 record=load(proof['scores']);p=record['models']
 rows,P,nat,lab,D=assemble(8192)
 keep=np.array([v['eligible']for v in rows])
 rows=[v for v in rows if v['eligible']];old=next(iter(P))
 assert record['order']==[a['root']for a in rows]
 scores={old:P[old][keep]}
 combos=[('R1',8192),('R1',16384),('R1',32768),('R2',32768),('R3',32768)]
 m=np.isfinite(D[old]);ids=read(Z/'bank/dev.json')['rows']
 assert [a['root']for a in nat if 'raw'in a]==[x[0]for x in ids]
 natural={old:D[old][m],'XS-Ref-parent.8192.mean.best.h1':D['XS-Ref-parent.8192.mean.best.h1'][m],'XS-Ref-parent.8192.mean.best.h2':D['XS-Ref-parent.8192.mean.best.h2'][m]}
 for name,n in combos:
  for ver in ('last','matched','dev_min'):
   for group,dest in [('menu',scores),('dev',natural)]:
    a=[np.array(p[f'{name}.{n}.s{i}.{ver}'][group])for i in range(3)]
    for s,v in zip(['s0','s1','s2','mean'],a+[np.mean(a,axis=0)]):dest[f'{name}.{n}.{s}.{ver}']=v
 put(X/'B-roots.gz',dict(order=record['order'],models=scores))
 put(X/'B-natural.gz',dict(ids=ids,models=natural))
 _,gid=np.unique([r[0]for r in ids],return_inverse=True)
 stats=[];w=np.array([r[1]for r in ids]);assert np.allclose(np.bincount(gid,w),1)
 def goal(k):return 2 if k.startswith('R2.')or k.endswith('h2')else 1
 for target in [1,2]:
  y=np.array([v[1+target]for v in ids]);mat=[];names=[];bins=[]
  for k,p0 in natural.items():
   if goal(k)!=target:continue
   pr=p0.clip(1e-7,1-1e-7)
   mat.append(np.bincount(gid,-np.log(np.where(y,pr,1-pr))*w));names.append(k)
  a=np.column_stack(mat);b=boot(len(a));avg=b@a/len(a);interval=ci(avg);diff=ci(avg-avg[:,[0]])
  for i,k in enumerate(names):
   pr=natural[k];stats.append(dict(target=target,model=k,worlds=len(a),rows=len(y),bce=a[:,i].mean(),lo=interval[i][0],hi=interval[i][1],
    ref=names[0],delta=(a[:,i]-a[:,0]).mean(),delta_lo=diff[i][0],delta_hi=diff[i][1],brier=w@((pr-y)**2)/len(a),bias=w@(pr-y)/len(a)))
 table(X/'tables/B-natural.csv',stats)
 menus(rows,scores,'B')
 print('scored',len(rows),len(scores),now())
if __name__=='__main__':
 with job('B metrics'):evaluate()
