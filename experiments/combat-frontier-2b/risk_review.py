"""Exact backward probability of death. The real HP enters this checker, never the planner."""
from audit_alt import *
from physical2 import compact
from functools import lru_cache
def one(a,hp,m,receipt):
    p=receipt.with_suffix('.gz')
    assert read(receipt)['sha']==digest(p)
    lines={}
    with gzip.open(p,'rt')as f:
        for line in f:
            tag,actor,x,y,*r=line.rstrip().split(',')
            assert actor==m and hp==x+'.'+y
            if tag!='PAIR':continue
            key=(*map(int,r[:8]),r[8],r[9],*map(int,r[10:12]))
            assert key not in lines
            lines[key]=op.word(r[13])
    counter=0
    @lru_cache(None)
    def turn(t,g,b,life):
        states,total=op.draws(a,g[-1],b)
        return sum(F(w,total)*after(t,g,h,r,3,0,life)for h,r,w in states)
    @lru_cache(None)
    def step(t,g,h,b,e,d):
        word=lines[compact(t,g,h,b,e,d)]
        charge,children,n,z=op.boundary(a,g,h,b,e,d,word)
        assert len(word)==z and charge>=0
        return charge,children,n
    @lru_cache(None)
    def after(t,g,h,b,e,d,life):
        nonlocal counter
        counter+=1
        if counter%80000==0:safe(False)
        fee,children,n=step(t,g,h,b,e,d)
        if fee>=life:return F(1)
        if not children:return F()
        life-=fee
        return sum(F(w,n)*(turn(t+1,ng,nb,life)if tick else after(t,ng,nh,nb,ne,nd,life))
            for tick,ng,nb,nh,ne,nd,w in children)
    t0=time.perf_counter()
    g0,=[g for g in op.roots(19)if hp==f'{g[1]}.{g[2]}']
    ans=turn(0,g0,op.deck(a),64)
    turn.cache_clear();step.cache_clear();after.cache_clear()
    observed=next(float(q['death'])for q in rows(DOC/'TALLY-ROOT.csv')if q['m']==m and q['hp']==hp and int(q['a'])==a)
    diff=abs(float(ans)-observed)
    assert diff<1.e-11
    return dict(a=a,hp=hp,m=m,n=len(lines),visits=counter,exact=str(ans),p=float(ans),error=diff,wall=time.perf_counter()-t0)
def check_tally():
    out=[];safe()
    for a,hp,group in [(6,'42.49',['D21','A21','N32']),(6,'42.48',['D21','A21','N32',H,V]),
                       (6,'39.47',['D21','A21','N32',H,V]),(27,'39.47',['D21','A21','N32',H,V]),
                       (24,'39.47',['D21','A21','N32',H,V])]:
        for m in group:
            if now()>=HAND:return
            folder=exact.ROOT if m in ('D21','A21')else ALT
            marker=folder/f'{a}-{hp.replace(".","_")}-{m}.ok'
            out.append(one(a,hp,m,marker))
            print(a,hp,m,out[-1]['visits'],out[-1]['error'],now(),flush=True)
    save(DOC/'SURVIVAL-CHECK.csv',out)
if __name__=='__main__':check_tally()
