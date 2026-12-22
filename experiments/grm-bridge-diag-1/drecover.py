"""Retain original summation for ties. The fold perturbation values remain untouched."""
from db import *
import dfolds as df
process0=df.process
def corrected(pp,j,sc,seen,audit,ref,mode):
 rows,a,t=process0(pp,j,sc,seen,audit,ref,mode)
 for r,x in zip(rows,ref,strict=True):
  # Original Judge.run computed the gains over all rows in a single mean.
  # process0 verified the original scorer, individual masks, and fold sums.
  r.update(sumB=r['Ob'],sumR=r['Or'],Ob=x['brier'],Or=x['relative'],retest=x['retest'])
 return rows,a,t
def run(mode):
 lock('protocol');df.process=corrected;df.run(mode,False)
 a=read(U/f'pool/{mode}.gz');rows=a['rows'];order=a['orders']['O']
 v=df.rerank([dict(z,Ob=z['sumB'],Or=z['sumR'])for z in rows],'O')
 idx={z:i for i,z in enumerate(order)}
 z=dict(maxDiff=max(max(abs(r['Ob']-r['sumB']),abs(r['Or']-r['sumR']))for r in rows),positions=sum(i!=idx[p]for i,p in enumerate(v)),largest=max(abs(i-idx[p])for i,p in enumerate(v)),common96=len(set(v[:96])&set(order[:96])),exactParentOrder=True)
 put(X/f'reduction-{mode}.json',z);print(z)
if __name__=='__main__':
 with job():run(sys.argv[1])
