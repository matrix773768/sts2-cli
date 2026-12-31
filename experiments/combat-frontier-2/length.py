"""Look for the first failure across different forecast lengths on development only."""
from trial import *
def explore(j):
    i,a,h,m=j
    tag=f'h{h}'+('-deep' if h==12 and m.startswith('C40')else '')
    path=namepath(tag,'flow',i,a)
    raw=execute('dev1','flow',i,a,28,h,1,m,path)
    data=scores(raw,i,a)
    for r in data:r.update(h=h)
    print(j,[(r['name'],round(r['R'],5)if r['mass']==0 else None,int(r['ms']))for r in data],flush=True)
    return data
def explore2():
    modes='C20,C21,C32,C33'
    seq=[(6,a,h,modes)for h in (12,5,20)for a in (15,22,10,19,1,3,4)]
    seq+=[(6,a,h,'C40,C42,C44,C55,C66,C77')for h in (7,12)for a in (15,22,10,19)]
    with ThreadPoolExecutor(3) as p:
        save(D/'LENGTH.csv',itertools.chain.from_iterable(p.map(explore,seq)))
if __name__=='__main__':explore2()
