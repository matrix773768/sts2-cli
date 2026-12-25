from read4 import *
from pilot4 import trial
def runs(i,a,t,mode):
    z=DP('k'+str(width(a,t)))
    y=layer(z,i,a,t,mode);z.close();return y
def tests():
    lab=Lab();out=[];c=Counter()
    for i in [0,4,7,18,19]:
        for a in (0,1,4,7,10,13,19,22,25,27):
            for k in range(5):
                s=seed(2001+k,i,a);v=lab.start(s);z=[v];rng=random.Random(s)
                while 'board'in v:
                    m=v['menu'];j=next((j for j,u in enumerate(m)if u[0]in 'HIPRFV'and k%2),rng.randrange(len(m)))
                    v,=lab(actions=[j]);z.append(v)
                try:replay(s,z,c)
                except Exception:put(K/f'incident/random-{s}.gz',z);print(s,flush=True);raise
        print(i,c,now(),flush=True)
    lab.close()
    for i in (0,4,7,18,19):
        for a in (0,1,2,3,4,5,6,7,10,13,19,22,25,27):
            t=2 if i in (7,19)else 4
            x=[runs(i,a,t,m)for m in (1,2)]
            assert [{k:v[:2]for k,v in y['v'].items()}for y in x][0]=={k:v[:2]for k,v in x[1]['v'].items()}
            z=Reverse('r8');r=z.cell(a,roots(i),t);z.close()
            assert r['v']=={k:l for k,(l,u,m)in x[0]['v'].items()}
            out.append((i,a,r,x))
        print(i,len(out),now(),flush=True)
    put(K/'pilot/checks.gz',dict(c=c,modes=out))
if __name__=='__main__':tests()
