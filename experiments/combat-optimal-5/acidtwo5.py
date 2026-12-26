"""Actual cards without the name-level mask, fixed publicly executable prefix.
The objective here ends after the second enemy action."""
from trinity5 import *
from fractions import Fraction as F
import re
D='DefendIronclad';H='Headbutt';T='BattleTrance'
def bonus(triple):
    a,s,p=triple
    if p=='StoneArmor':return 3,0
    if p=='Unmovable':return 0,5
    if p!='BarricadeCard':return 0,0
    return (5 if a=='IronWave'else 0)+skill_block(s),0
def skill_block(s):
    return {'ColossusCard':4,'FlameBarrierCard':12,'Impervious':30,'Taunt':6,'ShrugItOff':8,'EvilEye':8}.get(s,0)
def expected(triple,deck=9,defends=3):
    fixed,extra=bonus(triple)
    return F(sum(math.comb(defends,j)*math.comb(deck-defends,5-j)*max(0,16-fixed-5*min(j,3)-extra*int(j>0))for j in range(defends+1)),2*math.comb(deck,5))
def play_two(p,inp,use=True,extra=True):
    f,action,y,given=open_acid(p,inp,use)
    b=f['board'];assert b['energy']==3 and b['enemies'][0]['attack']==[5,2]
    names=[v['kind']for v in given];tri=names if names and extra else ('','','')
    a,s,power=tri
    picks=[];pub=[]
    def tap(k,free=False):
        nonlocal y
        for j,d in enumerate(y['detail']):
            if k=='end':
                if d!='EndTurn':continue
            else:
                if not d.startswith('PlayCard'):continue
                ix=int(re.search(r'hand_idx: (\d+)',d).group(1))
                c=y['board']['hand'][ix]
                if c['kind']!=k or bool(c['cost_modifiers'])!=free:continue
            break
        else:raise KeyError((k,y['detail']))
        pub.append(sha(raw(y)));picks.append(j);y=p(actions=[j])[0]
    tap(D);tap(H);assert y['board']['top'][0]['kind']==D
    tap(T);tap(D);assert y['board']['block']==10
    if power in ['BarricadeCard','StoneArmor','Unmovable']:tap(power,True)
    if power=='BarricadeCard':
        if a=='IronWave':tap(a,True)
        if skill_block(s):tap(s,True)
    tap('end');q=y['board']
    assert q['hp']==b['hp']and q['energy']==3 and len(q['hand'])==5 and q['turn']==2
    fixed,extra=bonus(tri)
    assert q['block']==(fixed if power=='BarricadeCard'else 0)
    n=min(sum(r['kind']==D for r in q['hand']),3)
    hit=q['enemies'][0]['attack'];assert hit in (None,[16,1])
    for _ in range(n):tap(D)
    expected=0 if hit is None else max(0,16-fixed-5*n-int(n>0)*extra)
    tap('end');assert b['hp']-y['board']['hp']==expected
    pub.append(sha(raw(y)))
    return dict(inp=inp,start=sha(raw(f)),open=action,grant=names,tape=picks,public=pub,cost=expected,attacked=hit!=None,defends=n,flat=fixed,first=extra)
def run(tag,n):
    q=Probe('g3');count=Counter();c=0;errs=0
    for j,use in enumerate([False,True]):
        z=play_two(q,prefix(32570),use)
        assert z==play_two(q,prefix(32570),use)
        store(f'generated/guarded/{tag}/real{j}.gz',z)
    # Filter solely on opening cards, before activation. No peeking at
    # generated cards or future combat results.
    seq=itertools.islice(masters('development'),49300,49300+n)
    ids=[]
    for j,master in enumerate(seq):
        if j%1000==0:print(j,c,errs,now(),flush=True)
        inp=control(seed(master,0,0));f=q(**inp)[0]
        if not {D,H,T}<={r['kind']for r in f['board']['hand']}:continue
        ids.append(j)
        try:
            z=play_two(q,inp)
            assert z['start']==sha(raw(f))
            if c%9==0:assert play_two(q,inp)==z
            count.update(z['grant']);c+=1
        except (ValueError,KeyError,AssertionError,IndexError)as exc:
            errs+=1
            z=dict(inp=inp,error=traceback.format_exc()[-850:])
            if errs<=3:print(z,flush=True)
        store(f'generated/guarded/{tag}/trials/{j:05}.gz',z)
    q.close()
    store(f'generated/guarded/{tag}/summary.json',dict(n=n,count=c,eligible=ids,errors=errs,seen=count,at=now()))
    print(n,c,errs,len(count),now(),flush=True)
def proof(tag):
    # Collapse by additive and first-play bonuses. Reproduce the probability
    # through a different index: ordered pairs drawn on turn one, then each
    # physical five-card subset of the seven remaining in the bag.
    assert read(J/f'generated/guarded/{tag}/summary.json')['errors']==0
    f=base();b=f['board'];bag=[c['kind']for c,n in b['bag']for _ in range(n)]
    assert len(bag)==9 and bag.count(D)==3
    pairs=Counter()
    for seq in itertools.permutations(range(9),2):
        for rest in itertools.combinations(set(range(9))-set(seq),5):
            pairs[sum(bag[j]==D for j in rest)]+=1
    dist=Counter(bonus(tri)for tri in cross());assert sum(dist.values())==16038
    rows=[];total=0
    baseline=expected(('','',''))
    for (f,e),n in sorted(dist.items()):
        v=F(sum(count*max(0,16-f-5*j-e*bool(j))for j,count in pairs.items()),2*sum(pairs.values()))
        assert all(expected(tri)==v for tri in cross()if bonus(tri)==(f,e))
        total+=n*v
        rows.append(dict(flat=f,extra=e,count=n,probability=str(F(n,16038)),loss=str(v),saving=str(baseline-v)))
    assert sum(expected(tri)for tri in cross())==total
    sheet('TWO-TURN',rows)
    print(pairs,baseline,total/16038,float(baseline-total/16038),now(),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='run':run(sys.argv[2],int(sys.argv[3]))
    else:proof(sys.argv[2])
