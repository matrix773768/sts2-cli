"""Standalone public reproduction of the registered primary endpoint. Only requires NumPy."""
from pathlib import Path
import csv
import numpy as np
def read(filename):
    with (Path(__file__).parent/'results'/filename).open(encoding='utf-8',newline='') as stream:
        return list(csv.DictReader(stream))
def main():
    rows=read('paired.csv')
    family=np.zeros((873,2,3))
    for r in rows:
        j=int(r['cluster']);k=['Elite','Boss'].index(r['room'])
        assert family[j,k,0]==0
        for s in (26121801,26121802,26121803):
            for w in (40,160):
                td,mc=(int(r[f'{s}-W{w}-{m}_Y']) for m in ('TD','MC'))
                family[j,k]+=np.array([1,td-mc,100*((td>0)-(mc>0))])
    assert np.all(family[:,:,0].sum(0)==3072) and np.all(family[:,:,0].sum(1)>0)
    def measure(sums):return (sums[:,:,1:]/sums[:,:,:1]).mean(1)
    point=measure(family.sum(0,keepdims=True))[0]
    boot=np.random.Generator(np.random.PCG64(26121890))
    stats=[]
    for _ in range(200):
        ix=boot.integers(0,len(family),(100,len(family)))
        stats.append(measure(family[ix].sum(1)))
    lo,hi=np.quantile(np.concatenate(stats),[.025,.975],axis=0)
    ref,=[q for q in read('contrasts.csv') if (q['room'],q['contrast'],q['training'])==('balanced','TD-MC','all')]
    for j,cols in enumerate((('Y','lo','hi'),('win_pp','win_lo','win_hi'))):
        values=[point[j],lo[j],hi[j]]
        assert np.allclose(values,[float(ref[k]) for k in cols],rtol=0,atol=1e-10)
        print(cols[0],*values)
if __name__=='__main__':main()
