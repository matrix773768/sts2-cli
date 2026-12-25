from dp import *
def check():
    z=DP();r={v['root']:v for v in csv.DictReader((PAR/'ROOTS.csv').open())if v['status']=='EXACT'}
    n=0;obs=0;ex={}
    op={(v['root'],v['hand']):v for v in csv.DictReader((PAR/'OPENING.csv').open())if v['proven']!='NA'}
    for i in range(7):
        q=read(K/f'pilot/D0/{cell(i,0)}.json')[0];assert ok(q)
        for g in roots(i):
            k=rid(g);assert q['v'][k][0]==r[k]['L']==r[k]['U'];n+=1
            if i==0:
                for (key,h),v in op.items():
                    if k!=key:continue
                    hand=tuple(h.count(x)for x in LET)
                    l,u,m,p,c,s,o,_=z.call(1,0,8,g,sub(deck(0),hand),hand,full=True)
                    assert l==u==v['L']
                    ties={show(a)for a,(_,_,hi)in o.items()if hi==l}
                    assert ties==set(v['proven'].split(' | '));obs+=1
                    if h=='SDDDB':ex[k]=sorted(ties)
    assert n==53 and obs==38
    z.close()
    put(K/'pilot/anchor.json',dict(n=n,obs=obs,flip=ex));print(n,obs,ex)
if __name__=='__main__':check()
