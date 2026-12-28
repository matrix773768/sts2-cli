"""Post-result diagnostics. Keep the primary tables frozen and put extra effort only into named errors."""
from aggregate import *
def follow():
    z=lock();pts=get('readout/points.gz');pop=rows('panel')
    errors=[w for w in pts if w['mistake']and w['first']]
    task=dict(at=now(),lock=digest(OUT/'lock.json'),code=digest(HOME/'casework.py'),
         scope="All baseline positive certified losses. Extra capacity only if the size of the loss is unresolved.",
         ids=[[w['ix'],w['h']]for w in errors],effort=GIANT,width=1200,unique=7100000)
    save('cases/schedule.json',task)
    output=[]
    with serve('c')as p:
        for w in errors:
            ix,h=w['ix'],w['h'];q=read('panel',ix)[1][h];r=pop[w['i']]
            v=get(('more'if w['level']==1000000 else 'main')+'/'+w['s']+'.gz')
            if not w['exact']:
                t=solve(p,r,q,GIANT,1,1200,7100000)
                assert t['RC'][:len(v['RC'])]==v['RC']and all(a[:22]==b[:22]for a,b in zip(v['RS'],t['RS']))
                save(f'cases/extra/{ix}-{h}.gz',t)
                v=t
            d=point(q,v);assert d['reg']>=w['reg']and d['cap']<=w['cap']
            output.append(dict(**detail(dict(w,**d,level=v['RS'][-1][1])),nodes=d['calls'],distinct=d['states'],ms=d['elapsed'],
                     next_id=v['RS'][-1][5],old_lo=hp(w['reg']),old_hi=hp(w['cap'])))
            print(ix,h,d['reg']/Q,hp(d['cap']),d['calls'],hp(d['sl']),hp(d['gl']),round(d['elapsed']))
    table('FOCUS.csv',output)
if __name__=='__main__':follow()
