from tlink import *
def sparse(s):return {i:x for i,x in enumerate(s)if x}
with closing(ma.E58()) as h,closing(Live(3)) as p:
    for n in range(250301,250305):
        f=ma.m.open_live(p,dict(seed=opt(0,10,n)[1],init=True))
        g=ma.m.Game8(f);s=g.init
        print([c['kind'] for c in f['board']['hand']],len(s),g.code,sparse(s),sparse(g.start))
        if n!=250301:continue
        acts=ma.m.compare8(g,s,h.u,f)
        print(acts)
        q,_=ma.decide(h.h,g,s,h.u,'S',0)
        print({k:q[k]for k in ('path','quote','m','fee','ns')},str(q['report']['F'])[:280])
        for a in q['path']:
            c,d,t,den,ys=h.u.step(g,s,a)
            print('STEP',a,c,d,t,den,len(ys),sparse(ys[0][1]))
            s=ys[0][1]
