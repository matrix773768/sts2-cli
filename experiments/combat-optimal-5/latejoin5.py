"""Compute complete staged selection costs including all physical triples.
Every table retains its own versions and action domain. No private logs."""
from wealth5 import *
import neutralreport5 as ordered,evidence5
from fractions import Fraction as F
def single():
    setup()
    for card in sorted(choices):
        f=w.context(a.SKIP,card);k=w.name(a.SKIP,card)
        for t in (1,2,3,5,6,7,8,9):
            if left()<2480:return
            q=reach5.layer(k,f,0,t,'coinalone',33100000,'coinalone','coinB',1820000)
            if q['status']not in ('lower','interval','feasible'):break
def join():
    table={}
    for name in ['CASCADE-MENU','NEUTRAL','SEVEN']:
        for z in csv.DictReader((DOC/(name+'.csv')).open()):
            key=(z.get('attack',a.SKIP),z['card']if name=='SEVEN'else z['white'])
            table[key]=(F(z['lower']),F(z['upper']))
    assert len(table)==894
    out=[];results=[];proof=[]
    setup()
    def total(phase):
        for order in ('AC','CA'):
            for relax in (0,1):
                (l,x),(u,y)=[ordered.fold(table,order,j,relax)for j in (0,1)]
                assert l<=u
                results.append(dict(domain=phase,order=order,relax=relax,lo=float(l),hi=float(u),lower=str(l),upper=str(u),
                    n=len(table),exact=sum(lo==up for lo,up in table.values()),width=float(u-l)))
                proof.append(dict(phase=phase,order=order,relax=relax,lower=x,upper=y))
                print(phase,order,relax,float(l),float(u),len(table),results[-1]['exact'],now(),flush=True)
    for label,domains in [('five',['finalcross','purity']),('gold',['coincross','coinalone'])]:
        path=J/'reach'/domains[0]/'plan.json'
        if not path.exists():continue
        cfg=read(path)
        jobs=cfg['jobs']+([]if label=='five'else [[a.SKIP,k]for k in sorted(choices)])
        a.C0=w.C0=neutrals if label=='five'else choices
        for atk,cp in jobs:
            k=w.name(atk,cp)
            arr=[]
            f=w.context(atk,cp)
            for d in domains:
                for p in sorted((J/'reach'/d/k).glob('*/result.json')):
                    z=evidence5.norm(p);assert z['root']==sha(raw(f))
                    if z['signature']:assert hashfile(p.parent/read(p)['file'])==z['signature']
                    arr.append(z)
            if not arr:
                out.append(dict(attack=atk,white=cp,batch=label,proof='missing'));continue
            b=evidence5.combine(arr)
            out.append(dict(attack=atk,white=cp,batch=label,**b))
            price=F(b['lower']or 0),F(b['upper'])if b['upper']else None
            if (atk,cp)in table:
                assert table[atk,cp]==price
            else:table[atk,cp]=price
        total(label)
    print(Counter((z['batch'],z['proof'])for z in out),now())
    if 'publish'in sys.argv:
        sheet('LATE',out);sheet('ORDER39',results);publish('ORDER39-PROOF.json',proof)
if __name__=='__main__':
    if sys.argv[1]=='single':single()
    else:join()
