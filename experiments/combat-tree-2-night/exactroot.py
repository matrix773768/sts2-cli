"""Use OPTIMAL-5 as a sealed integer library on present public states."""
from oracle2 import *
from hardrun import observe
from inspect2 import code
def matches(m,u,g,s,a):
    x=m.step(g,s,a);y=u.step(g,s,a)
    def norm(t):
        c,d,q,z,rows=t
        w=Counter()
        for j,h in rows:w[h]+=Fr(j,z)
        return c,d,q,w
    if norm(x)!=norm(y):
        print('step mismatch',a,x[:4],y[:4],len(x[4]),len(y[4]),flush=True)
        print('state delta',[(i,b,c)for i,(b,c)in enumerate(zip(x[4][0][1],y[4][0][1]))if b!=c][:10])
        raise ValueError('transition')
    return x
def host():
    return observe('v2')
def inspection(m,g,s,t,name='-'):
    r,b,c=g.units(t,s)
    x=m.call(g,'inspect',s,t,r,b,c,1800000,1800000,0,name)
    if x[0]=='stop':return dict(stop=x[1])
    val,den,n,e,ns=x
    assert int(den,16)==(b*c**r)**t
    return dict(v=str(Fr(int(val,16),int(den,16))),n=int(n),e=int(e),ns=int(ns))
def certificate(m,u,g,s,t,key,cap=300000,dual=True,limit=5000000):
    file='truth/'+key
    if (OUT/(file+'.json')).exists():
        x=get(file+'.json')
        assert x['s']==list(s)and x['t']==t
        return x
    (OUT/file).parent.mkdir(exist_ok=True,parents=True)
    witness=file+'.txt'
    assert not(OUT/witness).exists()
    v=m.solve(g,s,t,limit=limit,cap=cap,witness=witness)
    x=dict(ver=m.d.name,src=m.meta['src'],s=s,t=t,v=v,compatible=None)
    if 'stop'not in v and dual:
        lo=inspection(m,g,s,t)
        x['lo']=lo
        assert lo.get('v',v['lo'])==v['lo']
    if 'stop'not in v and v['up']!='inf':
        hi=inspection(m,g,s,t,witness)
        assert hi['v']==v['up']
        x['hi']=hi
        x['digest']=pin(OUT/witness)
        rev={};first=None
        with (OUT/witness).open()as tape:
            for line in tape:
                *y,left,roll,a=map(int,line.split())
                state=tuple(y)+tuple([0]*(387-len(y)))
                assert len(y)==m.width
                if state in rev and rev[state]==a:continue
                rev[state]=a
                actions=sorted(m.menu(g,state));ctrl=sorted(u.menu(g,state))
                if actions!=ctrl:
                    first=dict(cause='menu',s=state,a=a,old=actions,new=ctrl);break
                try:matches(m,u,g,state,a)
                except ValueError:
                    first=dict(cause='step',s=state,a=a);break
        x['compatible']=first is None
        x['visited']=len(rev)
        if first:x['first']=first
    save(file+'.json',x)
    return x
def compatible(m,u,r):
    g=projection(r);s=g.init
    if s[3+24]==19:
        # Redraw is outside the historical contract. Observe and execute
        # an explicit pass before asking the old solver ANY question.
        y=u.step(g,s,81)
        assert y[:4]==(0,0,0,1)
        g.init=s=y[4][0][1]
    assert sorted(m.menu(g,s))==sorted(u.menu(g,s))
    return g
def summary(x):
    v=x['v'];return [v.get('stop','ok'),v.get('lo'),v.get('up'),x.get('lo',{}).get('v'),x.get('visited'),x.get('compatible')]
def main():
    rows=oldrows()
    with oracle()as m,host()as u:
        for k,t in [('30210',3),('5777',4)]:
            g=compatible(m,u,rows[k]);s=g.init
            v=certificate(m,u,g,s,t,k+'main')
            print(k,summary(v))
            if v.get('first'):print(v['first']['cause'],v['first'].get('old'),v['first'].get('new'))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
