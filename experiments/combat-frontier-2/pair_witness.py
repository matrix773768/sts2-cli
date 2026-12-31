"""Explain same-menu switches by telescoping each cost through physical optimal recourse.
At each payment record whether the attacker has survived, and expected total costs
conditional on having to face that attack. All weights stay rational.
"""
from duolive import *
from trial import peak,ram
from collections import Counter
cases={'focus':('T',7,1),'spike':('T',8,22),'late':('T',8,4),'premature':('break',7,22),'postpone':('break',7,4)}
def seq(v):return '.'.join(v)
def solve(name):
    ready()
    label,i,a=cases[name]
    [pick]=[x for x in rows(D/'REACH-EXTREME.csv')if x['example']==label and int(x['i'])==i and int(x['a'])==a]
    key=int(pick['master']);k=int(pick['index'])
    p=W/f'duoreal-{i}-{a}.gz';log=read(p.with_suffix('.check'))
    assert digest(p)==log['sha'] and int(pick['in_menu'])==int(name!='postpone')
    [world]=[x for x in orjson.loads(gzip.open(p).read())if x['master']==key]
    [orig]=[u for u in world['rows']if u['m']=='T']
    off,z,(g,h,b,en,d),act,c,opts,alt=orig['log'][k]
    root=(tuple(g),tuple(h),tuple(b),en,d)
    w1,w2=tuple(pick['act'].split('.')),tuple(pick['alt'].split('.'))
    assert word4(w1)==act and word4(w2)==alt[0] and word4(w1)in opts
    assert int(pick['in_menu'])==int(word4(w2)in opts)
    assert w1[-1]==w2[-1]=='E'
    with closing(Script(i,a))as actor:
        controls={m:[seq(path),fee,quoted]for m,(path,fee,quoted)in actor.costs(vector(z,root)).items()}
        assert controls['D21'][0]==pick['alt']
    t=read(W/f'pairquote-{i}-{a}.check')['t']-z
    tag='k'+str(op.width(a,t))
    fresh=True;n=0
    with closing(op.DP(tag))as reader:
        @lru_cache(None)
        def call(s,depth):
            nonlocal fresh,n
            assert depth>0
            g,h,b,en,d=s
            l,u,_,path,c,_,menu,_=reader.call(int(fresh),a,depth,g,b,h,en,d,fresh)
            n+=1;fresh=False
            if not n%100:
                ready(False);assert peak(reader.p)<5.5e9 and ram()>4e9
            assert l==u
            return F(l),path,c,menu
        value,optimal,_,full=call(root,t)
        assert set(full)==set(op.segments(a,*root[:2],en,d))
        def run(word):
            cost,lo,hi=full[word]
            assert lo==hi
            total=F(lo);turns=[]
            at=Counter({root:F(1)});past=Counter()
            settled=F(0);expense=F(0);first=[]
            for j in range(t):
                if not at:break
                if j==1:
                    for y,p0 in at.items():
                        v,pth,c,_=call(y,t-j)
                        first.append(dict(hand=op.hand(y[1]),bag=op.hand(y[2]),p=str(p0),q=str(v),act=seq(pth),pay=c))
                    assert sum(F(v['p'])*F(v['q'])for v in first)==total-cost
                cnt=sum(at.values());guarded=F(0);paid=F(0);kill=F(0)
                target=[Counter(),Counter()]
                open_mass=Counter()
                next_wave=Counter();spent=Counter()
                for energy in range(3,-1,-1):
                    us=[s for s in at if s[-2]==energy]
                    for s in us:
                        p=at.pop(s);fee=past.pop(s,F(0))
                        if j==0:
                            v,path,c=total,word,cost
                        else:v,path,c,_=call(s,t-j)
                        due,ns,den,length=op.boundary(a,*s,path)
                        assert c==due and length==len(path)
                        paid+=p*c
                        if not ns:
                            settled+=p;kill+=p
                            assert c==0 and v==0
                            continue
                        assert sum(item[-1]for item in ns)==den
                        for advance,g,b,h,e,d,w in ns:
                            u=p*w/den;carried=(fee+p*c)*w/den
                            if advance:
                                assert path[-1]=='E' and len(ns)==1
                                for ix,stat in enumerate(target):
                                    if g[ix+1]:
                                        stat['p']+=u
                                        stat['pay_now']+=u*c
                                        stat['all']+=fee+u*v
                                        stat['later']+=u*(v-c)
                                block=(g,b)
                                open_mass[block]+=u;spent[block]+=carried
                            else:
                                assert c==0 and e<energy
                                y=(g,h,b,e,d)
                                at[y]+=u;past[y]+=carried
                assert not at and not past
                paid_next=Counter()
                for (g,b),w in open_mass.items():
                    hands,den=op.draws(a,g[-1],b)
                    for h,remain,num in hands:
                        y=(g,h,remain,3,0)
                        next_wave[y]+=w*num/den
                        paid_next[y]+=spent[g,b]*num/den
                assert sum(next_wave.values())+settled==1
                expense+=paid
                row=dict(turn=z+j+1,through=str(cnt),paid=str(paid),kill=str(kill),done=str(settled))
                for ix,stat in enumerate(target):
                    p=stat['p']
                    row['alive'+str(ix)]=str(p)
                    for name1 in ('all','later','pay_now'):
                        row[name1+str(ix)]=str(stat[name1]/p)if p else None
                    row['saved'+str(ix)]=str((total-stat['all'])/(1-p))if p<1 else None
                turns.append(row)
                at=next_wave;past=paid_next
            assert not at and settled==1 and expense==total
            return dict(action=seq(word),now=cost,future=str(total-cost),J=str(total),schedule=turns,first=first)
        x,y=run(w1),run(w2)
        assert abs(float(F(x['J'])-F(y['J']))-float(pick['gain']))<1e-9
        assert abs(float(F(x['J'])-value)-float(pick['gap']))<1e-9
        out=dict(name=name,n=n,origin=pick,version=tag,depth=t,optimal=seq(optimal),V=str(value),controls=controls,T=x,D21=y)
        dump(W/f'pw-{name}.json',out)
        print(name,n,[(m['action'],m['now'],round(float(F(m['future'])),4))for m in [x,y]],flush=True)
def allcases():
    selected=[]
    for key in cases:
        dst=W/f'pw-{key}.json'
        if not dst.exists():
            r=subprocess.run([sys.executable,'-B',__file__,key])
            assert r.returncode==0
        x=read(dst)
        for m in ('T','D21'):
            p=x[m]
            for row in p['schedule']:
                selected.append(dict(case=key,arm=m,action=p['action'],payment=p['now'],expected=float(F(p['J'])),**{u:float(F(v))if v!=None else None for u,v in row.items()}))
    save(D/'SCHEDULE.csv',selected)
if __name__=='__main__':
    if len(sys.argv)>1:solve(sys.argv[1])
    else:allcases()
