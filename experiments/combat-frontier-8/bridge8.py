"""Conversion tests, not historical natural fights. Synthetic public fields use
the exact native pre-deal translator. No observations from later play."""
from lab8 import *
from windows8 import ex,ask,exe,textbag
import wire8 as w
from public8 import wire,decode
from lock8 import f4
def card(name,c):
    return dict(kind=name,cost=c.cost,base_cost=c.cost,level=0,block=c.block,damage=c.hit,card_type='Attack'if c.hit else 'Skill')
def public(hp,pressure,bag,trash=(),top=(),bottom=(),v=()):
    return dict(phase='PlayerTurnStart',block=0,hand=[],powers=[],max_energy=3,bag=bag,discard=list(trash),top=list(top),bottom=list(bottom),
        enemies=[dict(hp=x,attack=[pressure[i],1],block=pressure[i+2],powers=[['Vulnerable',v[i]if v else 0]],kind='synthetic')for i,x in enumerate(hp)])
def axis(pool):return [(x,x.cost==99)for x in pool]
def oldwindows():
    cases=rows(R/'docs/combat-frontier-7/HAND.csv')
    pool=(w.Card(1,6),w.Card(1,0,5),w.Card(2,0,30),w.Card(2,8,expose=2))
    cards=list(map(card,['StrikeIronclad','DefendIronclad','Guard30','Bash'],pool))
    queries=[];report=[]
    for r in cases:
        for pin in (1,0):
            plan=[(int(r[k]),0,0,0,0)for k in 'xy']
            b=public([int(r['hp'])-21],plan[0],[[c,int(r[k])]for c,k in zip(cards,'sdk')if int(r[k])],top=[cards[3]]*pin,v=[pin])
            s,_=wire(b,axis=axis(pool),calendar=plan,samples=0,limit=0,tail=0,fixed=0)
            assert s==f4(r,pin)
            b['bag'].reverse()
            assert s==wire(b,axis=axis(pool),calendar=plan,samples=0,limit=0,tail=0,fixed=0)[0]
            queries.extend([s,wire(b,axis=axis(pool),calendar=plan,samples=2,limit=0,tail=0,fixed=0)[0],
                 wire(b,calendar=plan,samples=2,limit=0,tail=0,fixed=0)[0],
                 wire(b,horizon=2)[0],wire(b,horizon=4,limit=6000)[0]])
    vals=ask(queries)
    names=['exact','samples','sorted','scenario','online']
    sign=lambda v:1 if v>1e-8 else -1 if v< -1e-8 else 0
    for n,r in enumerate(cases):
        q=vals[n*10:n*10+10]
        d={k:q[i+5]-q[i]for i,k in enumerate(names)}
        assert abs(d['exact']-float(r['truth']))<1.e-8
        report.append(dict(j=n,**d))
    pairs=[(i,j)for i,a in enumerate(cases)for j,b in enumerate(cases)
          if all(a[k]==b[k]for k in ('hp','hand','s','d','k'))and (a['x'],a['y'])==(b['y'],b['x'])and float(a['truth'])>1e-8>float(b['truth'])and float(b['truth'])< -1e-8]
    assert len(pairs)==52,len(pairs)
    output=[]
    for k in names:
        output.append(dict(version=k,strict=sum(sign(x[k])==sign(x['exact'])!=0 for x in report),
         tied=sum(sign(x[k])==sign(x['exact'])==0 for x in report),
         flips=sum(sign(report[i][k])==1 and sign(report[j][k])==-1 for i,j in pairs),
         mae=st.fmean(abs(x[k]-x['exact'])for x in report)))
    table('ADAPTER',report);table('DISTORTION',output);print(output)
def parse(raw):
    return [x.splitlines()for x in subprocess.check_output([exe],input=raw.encode()).decode().split('.\n')[:-1]]
def dealcheck():
    deck=ex.tokens(0x11124);oracle=ex.Table(deck,7)
    cards=list(map(card,['StrikeIronclad','DefendIronclad','Headbutt','PommelStrike','ShrugItOff'],w.PIN))
    def names(text):return [cards[int(s)-1]for s in text]
    def bag(text):return [[cards[int(t)-1],n]for t,n in Counter(text).items()]
    wave=[(6,0,0,0,0)]
    q=[];want=[];cnt=Counter()
    for b in sorted({''.join(p)for n in range(len(deck)+1)for p in itertools.combinations(deck,n)}):
        for t in ['']+sorted(set(b)):
            rest=ex.remove(deck,b)
            v=public([41],wave[0],bag(ex.remove(b,t)),names(rest),names(t))
            req,_=wire(v,axis=axis(w.PIN),calendar=wave,mode='deal',extra=[5],samples=0)
            q.append(req);out,n=oracle.belief(b,t)
            want.append({(h,r):m/n for h,r,m in out});cnt['refill']+=len(b)<5
    got=parse(''.join(q))
    assert len(got)==len(want)==476
    for data,target in zip(got,want):
        obs={}
        for row in data:
            _,hand,left,t,bot,p=row.split()
            assert t==bot=='0'
            obs[textbag(int(hand)),textbag(int(left))]=float(p)
        assert set(target)==set(obs)and max(abs(p-obs[k])for k,p in target.items())<1e-12
    cnt['conditions']=len(q)
    return cnt
def sea():
    from price8 import op,DECKS
    from reach8 import extended
    pool=w.DUAL
    cards=list(map(card,['StrikeIronclad','DefendIronclad','Bash','AscendersBane','Bludgeon','IronWave','PommelStrike','ShrugItOff','Inflame','Impervious'],pool))
    wave=w.sea(24)
    for a in DECKS:
        deck=op.deck(a)
        for hp in itertools.product(range(39,43),range(47,50)):
            b=public(hp,wave[0],[[c,n]for c,n in zip(cards,deck)if n])
            req,_=wire(b,calendar=wave,axis=axis(pool),samples=0,limit=0,mode='loop')
            assert req==extended(deck,[hp])
    return 252
def main():
    verify('EXTEND');verify('RANK');guard()
    oldwindows();cnt=dealcheck();cnt['seapunk']=sea()
    print(cnt);log(D/'ALIGN.json',cnt)
if __name__=='__main__':main()
