"""Post hoc sensitivity only. A column constant in synthetic training carries no supervision.
Factor it into the intercept with the training value. Do not change production or native trials."""
from proba10 import *
def mask():
    bounds=support()
    before=list(map(float,(DOC/'WEIGHTS.txt').read_text().split()))
    w=before[:];const=[]
    for k,(a,bx)in enumerate(bounds):
        if a!=bx:continue
        const.append([NAMES[k],a])
        for j in range(32):
            w[704+j]+=w[j*22+k]*a
            w[j*22+k]=0
    with gzip.open(OUT/'synthetic.gz','rt')as f:
        n=0
        for row in f:
            if row.startswith('S '):
                v=list(map(int,row.split()[4:]))
                assert all(v[k]==a for k,(a,c)in enumerate(bounds)if a==c)
                if n%301==0:assert abs(neural(w,v)-neural(before,v))<1e-8
                n+=1
    assert n==38885+6693
    store('mask/bounds.json',dict(constants=const,rows=n,weights=w))
    print(const,n)
    units=[];moves=[]
    ids=[k for k in load('costs/lock.json')['ids']if roots(k)['meta']['room']=='Normal']
    with b.engine()as h:
        h.stdin.write('weights '+' '.join(map(str,w))+'\n');h.stdin.flush()
        assert h.stdout.readline().strip()=='end'
        for k in ids:
            meta=roots(k)['meta'].copy();del meta['key']
            old=load(f'costs/{k}.gz');m=old['paths']
            output=f'mask/{k}.gz'
            if not (OUT/output).exists():
                batch={}
                for j in ('E0','X1','X2','E1','E2'):
                    q,work=rescore(h,*root(k),plans()[j],m)
                    assert not work['cuts']
                    batch[j]=q
                store(output,batch)
            q=sampled(old)
            q.update({j:[F(x,24000)for x in v]for j,v in load(output).items()})
            for i,mv in enumerate(m):
                moves.append(dict(**meta,path=word(mv),**{j:rnd(q[j][i])for j in ('E0','X1','X2','E1','E2')}))
            for target,cols in [('F',['E0','X1','X2']),('V',['E0','E1','E2'])]:
                for method,prev in zip(cols,['E0',*cols[:-1]]):
                    units.append(unit(meta,m,q,target,method,prev,'mask'))
    print(table('MASK-POOL.csv',moves),table('MASK.csv',list(metric(units))))
