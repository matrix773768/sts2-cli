"""F3 one-draw / deal operators and F4 two-wave test. No lookup in the live planner."""
from hub7 import *
import supply7 as s
import audit_math as f4
from itertools import combinations
def stock3(extend=False):
    sys.path.insert(0,str(X.parent/'combat-frontier-3'))
    import exact3 as f3
    deck=f3.tokens(0x11124)
    verifier=f3.Table(deck,7)
    subsets=lambda st:sorted({''.join(p)for n in range(len(st)+1)for p in combinations(st,n)})
    totals=Counter()
    def stocks(b,t,d):
        return s.Stock(tuple(t),tuple(f3.remove(b,t)),(),tuple(d))
    for b in subsets(deck):
        for t in ['']+sorted(set(b)):
            rest=f3.remove(deck,b)
            states,den=verifier.belief(b,t)
            ref={(h,r):q/den for h,r,q in states}
            got={(''.join(h),''.join(z.mix)):p for h,z,p in s.deal(stocks(b,t,rest),5)}
            assert ref==got,(b,t,ref,got)
            totals.update(hands=1,pinned=bool(t),recycle=len(b)<5)
            if not extend and len(rest)>8:continue
            for h in subsets(rest):
                if len(h)>5:continue
                disc=f3.remove(rest,h)
                for card in '45':
                    if card not in h:continue
                    out,n=verifier.transition(h,b,t,2,0,int(card))
                    start=f3.remove(h,card)
                    got=Counter()
                    for c,z,mass in s.deal(stocks(b,t,disc),1):
                        got[f3.order(start+''.join(c)),f3.order(''.join(z.mix+z.top))]+=mass
                    want=Counter()
                    for a,r,_,_,_,m in out:want[a,r]+=m/n
                    assert got==want,(b,t,h,card,got,want)
                    totals.update(draws=1,topdraw=bool(t),reshuffle=not b and bool(disc),dry=not b and not disc)
    if extend:
        short=f3.Table('1245',7)
        for card in '45':
            out,n=short.transition('1245','','',2,0,int(card))
            assert n==1 and len(out)==1 and out[0][0]==f3.remove('1245',card)
            assert s.deal(s.Stock(),1)==(((),s.Stock(),1.),)
            totals.update(dry=1,draws=1)
    return dict(totals)
def cases():
    source=get(R.parent/'combat-frontier-4/solutions.gz')
    R0=defaultdict(list)
    for row in source:
        if row['word']in ('BH~B','HSS~'):R0[row['j']].append(row)
    return R0
def question(r):
    split,pin=r['word'].split('~')
    hit,g,v=f4.play(split,0)
    deck='S'*r['s']+'D'*r['d']+'K'*r['k']
    exact=f4.truth(deck,r['hp']-hit,r['x'],r['y'],v,pin)
    assert hit==21 and not g
    assert abs(float(exact)+8-r['real'])<1.e-8
    mapping=dict(S=s.Card(1,6),D=s.Card(1,0,5),B=s.Card(2,8,0,2),K=s.Card(2,0,30))
    z=s.Stock(tuple(mapping[q]for q in pin),tuple(sorted(mapping[q]for q in deck)))
    u=s.Unit(r['hp']-hit,v)
    needs=(s.Need(r['x']),s.Need(r['y']))
    return exact,z,u,needs
def exact4():
    groups=cases()
    reports=[];clocks=Counter()
    for j,group in sorted(groups.items()):
        results=[]
        for r in sorted(group,key=lambda v:v['word']):
            ex,z,u,n=question(r)
            values=[float(ex)]
            for loss,stock,unit,press in [('full',z,u,n),('zone',z.loose(),u,n),('fade',z,u._replace(exposed=0),n),
              ('both',z.loose(),u._replace(exposed=0),n),('flat',z,u,(s.Need((r['x']+r['y'])/2),)*2)]:
                start=tick()
                v=s.schedule(stock,unit,press)
                clocks[loss]+=tick()-start
                values.append(v['loss'])
                if loss=='full':
                    assert abs(values[0]-values[-1])<1e-9,(r['word'],r,ex,v)
                    values.extend([v['kill'],v['hold'],v['both']])
            results.append(values)
        a,b=results
        w=dict(j=j,part=r['part'],hp=r['hp'],hand=r['opening'],s=r['s'],d=r['d'],k=r['k'],x=r['x'],y=r['y'],pin=a[0]+8,plain=b[0]+8)
        for i,key in enumerate(('truth','full','kill','hold','joint','zone','fade','both','flat')):
            w[key]=b[i]-a[i]
        reports.append(w)
    assert len(reports)==288
    def sign(x):return (x>1.e-8)-(x< -1.e-8)
    turns=[]
    for a in reports:
        for b in reports:
            if all(a[k]==b[k]for k in ('hp','hand','s','d','k'))and (a['x'],a['y'])==(b['y'],b['x'])and sign(a['truth'])>0>sign(b['truth']):
                turns.append((a,b))
    assert len(turns)==52
    info=[]
    for k in ('full','zone','fade','both','flat'):
        count=Counter();loss=[]
        for a in reports:
            exact=sign(a['truth']);pick=sign(a[k])
            # tie leaves the first (plain) candidate in place
            count.update(n=1,truthTied=exact==0,miss=exact*pick<0,flat=pick==0 and exact!=0,
                ties=pick==0,agree=pick==exact,correct=(pick>0)==(exact>0)or not exact)
            loss.append(abs(a['truth'])if (pick>0)!=(exact>0)else 0)
        info.append(dict(mode=k,**count,missed=sum(v>1e-8 for v in loss),
                    loss=st.fmean(loss),worst=max(loss),flips=sum(sign(a[k])==1 and sign(b[k])==-1 for a,b in turns),ns=clocks[k]))
    return reports,info
def checks():
    strike=s.Card(1,6);defend=s.Card(1,0,5);bash=s.Card(2,8,0,2)
    z=s.Stock(top=(strike,defend))
    u=s.Unit(6)
    assert s.schedule(z,u,[s.Need(5,1)])['both']==0
    assert s.schedule(z,u,[s.Need(5,1)])['hold']==s.schedule(z,u,[s.Need(5,1)])['kill']==1
    assert s.schedule(z,u,[s.Need(5,2)])['both']==1
    assert s.schedule(s.Stock(top=(bash,)),u,[s.Need(0,1)])['kill']==0
    assert s.schedule(s.Stock(bottom=(strike,),mix=(defend,)*5),u,[s.Need(0)])['kill']==0
    assert s.schedule(s.Stock(top=(defend,)*5,bottom=(strike,)),u._replace(clock=1),[s.Need(0),s.Need(0)])['loss']==120
    assert s.schedule(s.Stock(top=(strike,)),s.Unit(9,1),[s.Need(0)])['kill']==1
    assert s.schedule(s.Stock(top=(strike,)),s.Unit(9),[s.Need(0)])['kill']==0
    assert s.schedule(s.Stock(top=(strike,)),s.Unit(9,strength=3),[s.Need(0)])['kill']==1
    assert s.schedule(s.Stock(top=(s.Card(99),)*5,bottom=(strike,)),s.Unit(9,1),[s.Need(0),s.Need(10)])['loss']==10
def main(write=False):
    guard(True)
    checks()
    t=stock3()
    print(t,flush=True)
    reports,info=exact4()
    print(*info,sep='\n')
    if write:
        table('HAND',reports);table('HAND_TEST',info)
        log(H/'hand.json',dict(single=t,checks=10,results=info,f4=digest(R.parent/'combat-frontier-4/solutions.gz')))
if __name__=='__main__':
    if 'extra'in sys.argv:
        t=stock3(True);assert t['reshuffle']and t['dry']
        print(t)
        log(H/'hand_plus.json',t)
    else:main('write'in sys.argv)
