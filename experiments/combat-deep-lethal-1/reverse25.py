"""Public trigger and finite-population target. Projections are priorities, never certificates."""
import math,itertools,functools,collections
def simple(c,st):
    if c['card_type']!='Attack':return 0
    n={'SwordBoomerang':3+int(c['level']>0),'TwinStrike':2,'Pummel':4+int(c['level']>0)}.get(c['kind'],1)
    return max(0,c['damage']+st)*n
def strength(board):return dict(board['powers']).get('Strength',0)
def now_damage(b):
    e=max(0,min(10,b['energy']))
    x=[0]*(e+1)
    for c in b['hand']:
        cost=max(0,c['cost']);d=simple(c,strength(b))
        for i in range(e,cost-1,-1):x[i]=max(x[i],x[i-cost]+d)
    return x[e]
def distribution(b):
    # Exact for the scalar public projection only. Engine samples implement the true mechanics.
    st=strength(b)
    def value(c):return simple(c,st)
    top=b['top'][:5];hand=[value(c) for c in top]
    pool=[value(c)for c,n in b['bag'] for _ in range(n)]
    source='bag'
    if len(pool)+len(hand)<5:
        hand.extend(pool);hand.extend(value(c)for c in b['bottom'][:5-len(hand)])
        pool=[value(c)for c in b['discard']+b['hand']]
        source='shuffle proxy'
    count=max(0,min(5-len(hand),len(pool)))
    def add(t,x):return tuple(sorted(t+(x,),reverse=True)[:3])
    start=tuple(sorted(hand,reverse=True)[:3]);dp={(0,start):1}
    for v,n in collections.Counter(pool).items():
        updated=collections.Counter()
        for (i,h),m in dp.items():
            g=h
            for j in range(min(n,count-i)+1):
                updated[i+j,g]+=m*math.comb(n,j);g=add(g,v)
        dp=updated
    mass=collections.Counter()
    for (i,h),m in dp.items():
        if i==count:mass[sum(h)]+=m
    total=math.comb(len(pool),count)
    assert total and sum(mass.values())==total
    return source,sorted(mass.items()),total
def target(board):
    enemy,=[e for e in board['enemies']if e['hp']>0]
    source,curve,total=distribution(board);acc=0
    for value,n in curve:
        acc+=n
        if acc*3>=total:break
    hp=enemy['hp']+enemy['block']
    return dict(goal=max(0,hp-value),future=value,available=now_damage(board),mass=curve,
                total=total,source=source,enemy=hp,incoming=math.prod(enemy['attack']or [0]))
def gate(pub,z):
    b=pub['board']
    if sum(e['hp']>0 for e in b['enemies'])!=1:return 'multiple',None
    if b['choice']is not None or len(pub['legal'])-int(pub['masked']is not None)<2:return 'choice',None
    if any(o['end'].get('terminal')and o['end']['hp']>0 for o in z.get('options',[])):return 'P_win',None
    v=target(b)
    if v['enemy']>max(14,1.35*(v['available']+v['future'])+6):return 'far',v
    return 'eligible',v
def nomination(end):
    if end.get('terminal'):return (int(end['hp']>0)*2-1,end['hp'],0)
    if sum(e['hp']>0 for e in end['enemies'])!=1:return (0,end['hp']-12,0)
    v=target(end);p=sum(m for x,m in v['mass']if x>=v['enemy'])/v['total']
    return (0,end['hp']+p*6,-v['enemy'])
def hidden(history,actions):
    table={}
    return all(a==table.setdefault(o,a)for o,a in zip(history,actions,strict=True))
def fixtures():
    def card(d):return dict(card_type='Attack' if d else 'Skill',level=0,kind='base',cost=1,damage=d)
    a=card(6);j=card(0)
    def toy(n,penalty):
        b=dict(bag=[[a,n],[j,6-n]],powers=[],top=[],bottom=[],discard=[],hand=[a,a,j],energy=2,
               enemies=[dict(hp=18,block=0,attack=[8,1])])
        u=target(b);assert u['total']==6
        def loss(attack):
            p=sum(m for x,m in u['mass'] if x+6*attack>=18)/6
            return (8*(attack==2)+penalty*(1-p),attack,p)
        return min(map(loss,[1,2]))
    assert toy(3,30)==(0,1,1) and toy(2,30)==(8,2,1) and toy(2,12)==(4,1,2/3)
    assert hidden([0,0],[1,1])and not hidden([0,0],[0,1])and hidden([0,1],[0,1])
    for n in range(1,11):
        cards=[card((i*7)%11)for i in range(n)]
        b=dict(top=[],bottom=[],bag=[[q,1]for q in cards],hand=[],discard=[],powers=[])
        mass=distribution(b)[1]
        expected=collections.Counter(sum(sorted((c['damage']for c in group),reverse=True)[:3])for group in itertools.combinations(cards,min(5,n)))
        assert mass==sorted(expected.items())
    return [toy(3,30),toy(2,30),toy(2,12)]
if __name__=='__main__':print(fixtures())
