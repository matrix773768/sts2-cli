"""Independent readback via v35p driver: auditor_menu plus physical_slots, rational evaluation."""
from play5 import *
from reference import ref,words
from fractions import Fraction as F
from functools import lru_cache
def won(s):
    assert len(s)==387 and not s[124]
    return not s[138] and not s[89] and ((s[380]==202 and s[5]==0) or
        (not any(s[h]for h in (3,4,5,60,236)) and s[55]not in (44,75)))
class Reader:
    def __init__(self,p,r):
        self.p=p;self.r=r
        self.step=lru_cache(maxsize=256)(self.edge)
    def edge(self,s,a):
        c,draw,turn,d,n,*rows=words(self.p,self.r,s,'step',a)
        assert len(rows)==n*388
        mass=Counter()
        for j in range(0,len(rows),388):
            assert rows[j]>0
            mass[tuple(rows[j+1:j+388])]+=rows[j]
        assert d>0 and sum(mass.values())==d
        return c,draw,turn,d,mass
    def menu(self,s):return words(self.p,self.r,s,'menu')
    def segment(self,s,path):
        bill=0
        assert path and not won(s)
        for i,a in enumerate(path):
            c,draw,t,d,law=self.step(s,a);bill+=c
            if i+1<len(path):
                assert not draw and not t and len(law)==1
                s=next(iter(law));assert not won(s) and not s[55]
        return bill,d,law
    def inspect(self,s,v):
        q,lo,hi,_,_,sel,bound=v['O'][0]
        assert not bound and q==Q and lo<=hi<INF and sel
        root=(*v['R'][sel-1][-2:],tuple(s))
        memo={(b,t,tuple(z)):(a,l,u,w)for b,t,a,l,u,w,*z in v['V']}
        assert len(memo)==len(v['V'])
        count=Counter();seen={}
        def read(key):
            b,t,s=key
            if won(s):return F(0),0
            if key in seen:count['repeat']+=1;return seen[key]
            assert b>0 and t>=0 and key in memo
            a,l,u,w=memo[key]
            assert a in self.menu(s)
            c,draw,time,d,law=self.step(s,a)
            total=F(c);worst=0
            count['rows']+=len(law);count['decisions']+=1
            if len(law)>1:count['random']+=1
            for h,m in law.items():
                value,top=read((b-1,t-time,h))
                total+=F(m,d)*value;worst=max(top,worst)
            assert w==worst+c and l<=Q*total<=u
            seen[key]=(total,w);return seen[key]
        value,top=read(root)
        assert len(seen)==len(memo) and lo<=Q*value<=hi
        return dict(count=count,value=str(value),worst=top)
def demo():
    pins()
    with serve()as p,old.serve('v35p')as tr,ref()as alt:
        for j in (76,609):
            r=get(f'legacy/{j}.json');v=get(f'pilot/t{j}.gz')
            a=Reader(alt,r).inspect(r['s'],v)
            print(j,a);assert F(a['value'])=={76:F(3),609:F(43,6)}[j]
        i=8;d=get(f'pilot/dev/{i}.gz');r=group('dev')[i];v=d['games']['X']
        ss=replay(tr,r,d['k'],v)
        start=control(v);s=ss[start]
        cv=band(p,r,s,3,1)
        reader=Reader(alt,r)
        facts=reader.inspect(s,cv)
        print(i,facts)
        plans={(b,t,tuple(z)):a for b,t,a,_,_,_,*z in cv['V']}
        fork=next(z[0]for z in v['T']if z[10]>1)
        a=v['T'][fork][1]
        c,draw,turn,den,mass=reader.step(tuple(ss[fork]),a)
        k,l=v['K'][fork-start][1:3]
        tally=Counter();other=None
        for u,w in mass.items():
            move=plans[k-1,l-turn,u]
            tally[move]+=w
            if move!=v['T'][fork+1][1]and other is None:other=u
        assert len(tally)>1 and sum(tally.values())==den
        print(den,tally)
        histories=[]
        for split in [tuple(ss[fork+1]),other]:
            obs=tuple(ss[0]);tape=[];states=[];paid=0;calls=[]
            for j in range(50):
                if won(obs):break
                states.append(obs)
                q=old.ask(p,r,'live5',[*old.cfg(),j,*([1,1,3,3]if j==0 else []),255,*obs])
                z=q['T'][0];route=path(z);calls.append(q)
                fee,d0,law=reader.segment(obs,route)
                assert fee==z[3]
                tape.append(route);paid+=fee
                if j<fork:obs=tuple(ss[j+1])
                elif j==fork:obs=split
                else:obs=next(iter(law))
                assert obs in law
            assert won(obs) and all(q['T'][0][4] in (1,2)for q in calls[start:])
            histories.append(dict(tape=tape,states=states,final=obs,paid=paid,calls=calls))
        u,w=histories
        assert u['tape']==[path(z)for z in v['T']] and u['states']==list(map(tuple,ss))
        assert u['tape'][:fork+1]==w['tape'][:fork+1] and u['tape'][fork+1]!=w['tape'][fork+1]
        print(u['tape'],w['tape'])
        save('demo/reveal.gz',dict(r=r,k=d['k'],i=i,at=start,fork=fork,den=den,mass=tally,v=v,plans=cv,info=facts,paths=histories))
        early=get('pilot/dev/9.gz');f=early['games']['X']
        s=replay(tr,group('dev')[9],early['k'],f)[first(f)]
        proof=band(p,group('dev')[9],s)
        assert proof['O'][0][2]==INF
        save('demo/cut.gz',dict(r=group('dev')[9],k=early['k'],at=first(f),state=s,v=f,proof=proof))
if __name__=='__main__':demo()
