"""An alternative finite-horizon reader for the two nontrivial T1 lines.
Rebuild all T2 transcripts as physical card permutations, draw actual
indices and reroll the A10 schedule with no call to rat5.enemy/draws.
"""
from ratcheck5 import *
from fractions import Fraction as F
from functools import lru_cache
ACTIONS={0:6,1:0,4:6,5:13,7:0,10:0}
def costs2(cards,foes):
    # An attacked flag is needed for Art of War. Candelabra is already spent.
    items={};seen=0
    def act(hand,raw,fuel,block,fast,spent,path):
        nonlocal seen;seen+=1
        damage=sum((9,7,0)[phase]*(3 if weak else 4)//4 for hp,phase,vul,weak,j in raw if hp)
        end=tuple((hp,phase,int(vul>=2),int(weak>=2),j)for hp,phase,vul,weak,j in raw if hp)
        key=(end,fast,4-int(spent))
        pay=max(0,damage-block)
        if key not in items or pay<items[key][0]:items[key]=pay,path
        for i,k in enumerate(hand):
            if k in (3,6)or not damage and not end:continue
            charge={0:1,1:1,4:0,5:2,7:1,10:1}[k]
            if charge>fuel:continue
            rest=hand[:i]+hand[i+1:]
            for slot in (range(len(raw))if k not in (1,7)else [0]):
                h,m,v,w,j=raw[slot];p=list(raw)
                if k not in (1,7):
                    if h==0:continue
                    left=max(0,h-ACTIONS[k]*(3 if v else 2)//2)
                    p[slot]=left,m,(v+2*(k==5)+(k==10))if left else 0,(w+2*(k==5))if left else 0,j
                guard=((5+fast)if k==1 else 6 if k==10 else 0)*3//4
                act(rest,tuple(p),fuel-charge,block+guard,fast+4*(k==7),spent or k in (0,4,5),path+[(k,j if k not in (1,7)else 0)])
    act(cards,foes,5,0,0,False,[])
    return items,seen
def probabilities(end):
    # At T3 a call can first be announced. Enemies in earlier slots
    # announce their moves first. They can bar later calls.
    out=[((),False,F(1))]
    for hp,move,v,w,j in end:
        opts=[1-move]if move<2 else [0,1]
        if j!=0 and move!=2:opts.append(2)
        new=[]
        for prev,taken,weight in out:
            options=opts+([]if taken else [3]*9)
            for m,n in Counter(options).items():
                new.append((prev+((hp,m,v,w),),taken or m==3,weight*F(n,len(options))))
        out=new
    assert sum(z for _,_,z in out)==1
    return out
def verify3(tag):
    begin=time.process_time();s,t=start(real(21234))
    c=read(J/f'rat/{tag}/three.json')
    assert len(c['all'])==len(opening(s,t))==40
    bound=F(c['best']);assert bound<7
    others=[a for a in c['all']if 'value'not in a]
    assert all(a['floor']>=bound for a in others)
    assert sorted(v[0]for v in opening(s,t).values())==sorted(a['floor']for a in c['all'])
    @lru_cache(440000)
    def final(args,hand,energy,fast,frail):
        roster=tuple(Rodent(j,h,h,move,vuln=v,weak=w)for j,(h,move,v,w)in enumerate(args))
        y=Turn(roster,hand,(),(),energy=energy,frail=frail,fast=fast,first=False)
        return independent_loss(y,t)
    @lru_cache(102400)
    def last(end,fast,e,unused):
        if not end:return F()
        assert len(unused)==8
        draws3=list(itertools.combinations(unused,5));assert len(draws3)==56
        frail=any(row[1]==2 for row in end)
        ev=F()
        for data,taken,w in probabilities(end):
            hits=tuple(q for q in data if q[1]<=1)
            if not hits:continue
            ev+=w*F(sum(final(hits,draw,e,fast,frail)for draw in draws3),56)
        return ev
    checks=[]
    for ix,v in enumerate(c['all']):
        if 'value'not in v:continue
        assert v['line']==[[8,ix+1],[1,0]]and v['floor']==2*(ix+1)and ix<=1
        file=J/f'rat/{tag}/price-{ix}.gz';assert hashfile(file)==v['child']
        rows=read(file)
        ref={(tuple(z['foes']),tuple(z['hand'])):z for z in rows}
        n=0;amount=0;visited=0;strict=0
        for pattern in itertools.product(*([[0,1],[0],[0,2]]if ix==0 else [[0,1],[1,2],[1]])):
            foe=tuple((h,pattern[j],0,0,j)for j,h in enumerate([21,18,20])if j!=ix+1)
            for h,mass in Counter(itertools.combinations(s.bag,5)).items():
                card=tuple(sorted((Counter(s.bag)-Counter(h)).elements()))
                entries,hits=costs2(h,foe);visited+=hits
                up=F(ref[pattern,h]['cost']);best=F(999)
                for key,(paid,path)in entries.items():
                    if paid>up:continue
                    value=paid+last(*key,card);strict+=1
                    best=min(best,value)
                assert up==best,(ix,h,pattern,best,up)
                amount+=mass*best;n+=mass
        score=amount/n+v['floor']
        assert score==F(v['value'])and n==5148
        checks.append(dict(index=ix,score=str(score),physical=n,nondominated=strict,t2histories=visited))
        print(checks[-1],time.process_time()-begin,now(),flush=True)
    assert len(checks)==2 and min(F(x['score'])for x in checks)==bound
    store(f'rat/{tag}/alternative.json',dict(at=now(),values=checks,price=str(bound),cpu=time.process_time()-begin,terminal=final.cache_info().misses))
if __name__=='__main__':verify3(sys.argv[1])
