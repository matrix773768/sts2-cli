"""Exact evaluation of a fixed online policy with public replanning.
The search procedure sees one current state at a time. No search values,
conditional payments, labels or execution seeds cross this boundary."""
from cases2 import *
from functools import lru_cache
from fractions import Fraction as Q
from statistics import fmean
class TooLarge(Exception):pass
def ask(h,r,s,a,c):
    if a in ['A','W','C640']:
        v=partial(h,r,'W0',cmd='branch',current=s)if a=='W'else branch(h,r,'D1' if a=='A'else a,current=s)
    else:v=quote2(h,r,c,s=s)
    d=v['D'][0];w=d[3].to_bytes(d[4],'little')
    b=next((x for x in v['F']if not x[0]and x[1]==d[2]),None)
    if b is not None:assert code(b)[:len(w)]==list(w)
    return list(w),d,b
def closed(r,label,a,c,escapes,limit=42000):
    g=adapt(r);at=now();ptr={};body=[];stage=set();visited=0
    with lifted()as u,service(Z/'shareTree' if a in ['A','W','C640']else label)as h:
        def value(s,forced=None):
            nonlocal visited
            idx=(s,tuple(forced or ()))
            if idx in ptr:return ptr[idx]
            if idx in stage or len(ptr)+len(stage)>limit or visited>176000:raise TooLarge()
            if len(ptr)%1024==0:guard()
            stage.add(idx)
            if forced is None:
                p,d,f=ask(h,r,s,a,c)
            else:p,d,f=list(forced),None,None
            x=s;fee=0
            for q,b in enumerate(p):
                assert b in u.menu(g,x)
                l,draw,turn,den,rows=u.step(g,x,b)
                assert sum(w for w,_ in rows)==den
                visited+=1
                fee+=l
                if q+1<len(p):
                    assert turn==draw==0 and len(rows)==1 and rows[0][1][3]!=0
                    x=rows[0][1]
            assert d is None or fee==d[5]
            assert not s[3+121]
            y=Q(fee);mass=0;kids=[]
            for w,z in rows:
                if z[3]:
                    j,tail=value(z)
                    y+=Q(w,den)*tail
                    kids.append([w,j])
                else:mass+=w
            assert mass+sum(w for w,j in kids)==den
            i=len(body);stage.remove(idx)
            body.append(dict(s=s,command=p,d=d,proposal=f,bill=fee,turn=turn,draw=draw,den=den,terminal=mass,kids=kids,q=str(y)))
            ptr[idx]=(i,y)
            return i,y
        status='done';ref={}
        for key,w in [('on',None),*escapes.items()]:
            try:
                i,q=value(g.init,w)
                ref[key]=[i,str(q)]
                print(a,r['rank'],key,i,str(q),round(float(q),5),round((now()-at)/1e9,1),flush=True)
            except TooLarge:
                status='cap';break
        return dict(controller=a,build=label,config=asdict(c) if c else None,rank=r['rank'],body=body,root=ref,spent=now()-at,visits=visited,status=status)
def arms():
    return {'D0':handle('D0'),'A':None,'W':None,'C640':None,'P3':handle('P3'),'C':Setup(fuel=60000),
      'H':Setup(5,10,5,0,60000),'HS':Setup(5,10,5,0,210000),'G':Setup(5,10,5,1,60000),
      'GS':Setup(5,10,5,1,210000),'HX':Setup(5,10,5,0,520000)}
def choices(k):
    if k!='30210':return {}
    v=get('scout/30210-D1.gz')
    return {'skip0':code(v['F'][0]),'skip3':code(v['F'][3]),'pair':[65,70,81]}
def evalset(folder,label,grid,cases,n=3):
    items=[(oldrows()[k],a,c)for a,c in grid.items()for k in cases]
    def run(i,j,x):
        r,a,c=x;k=r['rank']
        dest=f'{folder}/{k}-{a}.gz'
        if (OUT/dest).exists():return
        v=closed(r,label,a,c,choices(k))
        save(dest,v)
    parallel(enumerate(items),n,run)
def test():evalset('finish','v5',{'D0':handle('D0')},['30210','5777'],1)
def grid():evalset('finish','v5',arms(),['30210','5777'],4)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
