"""Independent second invoice. No OP4, planner, inventory or ranking imports.
Read actions, use labelled card positions for both deals and interrupts."""
from lab8 import *
from functools import lru_cache
from concurrent.futures import ProcessPoolExecutor
EDITS={3:[6],5:[8],6:[9],8:[4,5],9:[4,6],11:[4,8],12:[4,9],13:[5,5],14:[5,6],15:[5,7],
       16:[5,8],17:[5,9],18:[6,6],19:[6,7],20:[6,8],21:[6,9],23:[7,8],24:[7,9],25:[8,8],26:[8,9],27:[9,9]}
U=[64**j for j in range(10)]
def pack(xs):return sum(U[j]for j in xs)
@lru_cache(65536)
def spread(b):return [k for k,m in enumerate(U)for _ in range(b//m%64)]
@lru_cache(65536)
def chance(z,pool,active):
    taken=0
    if len(spread(pool))<z:
        taken=pool;z-=len(spread(pool));pool=active-taken%U[3]-taken//U[4]*U[4]
    assert pool>=0
    outcomes=Counter(map(pack,itertools.combinations(spread(pool),min(len(spread(pool)),z))))
    den=sum(outcomes.values())
    return [(taken+u,pool-u,m,den)for u,m in outcomes.items()]
@lru_cache(8192)
def moves(word):
    steps=[]
    while word:
        word,x=divmod(word,64);j,i=divmod(x-1,2)
        assert j in [0,1,2,4,5,6,7,8,9]and (not i or j in [0,2,4,5,6])
        steps.insert(0,(j,i))
    return steps
def check(a,pair,stream):
    active=pack([0]*5+[1]*4+[2]+EDITS[a])
    start=tuple(map(int,pair.split('.')))
    pending=defaultdict(F)
    def deal(z,hp,v,power,deck,b,prob):
        for hand,rest,m,n in chance(5,b,deck):
            shield=8 if hp[1]and z and z%3==0 else 0
            pending[(z,*hp,*v,power,0,shield,hand,deck,rest,0,3,0,0)]+=prob*m/n
    deal(0,start,[0,0],0,active,active+U[3],F(1))
    cost=done=F(0);cnt=draws=0
    for line in stream:
        if line.startswith(b'S '):
            assert not pending and done==1 and cnt==int(line.split()[2])
            return cost,cnt,draws
        prefix,key,*t=line.split()
        assert prefix==b'P' and key.decode()==pair and t[17]==b'0'
        state=tuple(map(int,t[:15]));p=pending.pop(state)
        z,h,k,s,g,power,x,y,hand,deck,b,top,e,d,_=state
        cnt+=1;hp=[h,k];v=[s,g];sh=[x,y];paid=0;interrupt=False
        assert p>0
        actions=moves(int(t[16]))
        for at,(j,i)in enumerate(actions):
            if not any(hp):
                assert j in (1,7,8,9)
                continue
            assert hand//U[j]%64 and not interrupt
            hand-=U[j];e-=[1,1,2,99,3,1,1,1,1,2][j]
            assert e>=0
            d+=[0,5,0,0,0,5,0,8,0,30][j]
            hit=[6,0,8,0,32,5,9,0,0,0][j]
            if hit:
                assert hp[i]>0
                n=(hit+power)*(3 if v[i]else 2)//2
                hp[i]=max(0,hp[i]-max(n-sh[i],0));sh[i]=max(0,sh[i]-n)
                if j==2:v[i]+=2
            if j==8:power+=2
            if j in (8,9):deck-=U[j]
            if j in (6,7) and any(hp):
                interrupt=True;draws+=1
                if not b:b=deck-(hand-hand//U[3]%64*U[3])-U[j]
                for plus,left,m,n in chance(1,b,b):
                    pending[(z,*hp,*v,power,*sh,hand+plus,deck,left,0,e,d,3-e)]+=p*m/n
        if not any(hp):done+=p
        elif not interrupt:
            dmg=9+z*2 if hp[0]and z else 0
            if hp[1]:dmg+=(13+2*(z//3),8+8*(z//3),0)[z%3]
            paid=max(0,dmg-d);cost+=p*paid
            v=[max(0,u-1)if life else 0 for u,life in zip(v,hp)]
            deal(z+1,hp,v,power,deck,b,p)
        assert paid==int(t[18])
    raise AssertionError('truncated')
def batch(a):
    guard();invoice=[];base=W/'long/D21'
    for j in (0,4,8):
        p=base/f'{a}-{j}-{j+4}.gz'
        assert digest(p)==get(p.with_suffix('.ok'))['sha']
        with gzip.open(p,'rb')as stream:
            for k in range(j,j+4):
                pair=f'{39+k//3}.{47+k%3}'
                cost,n,d=check(a,pair,stream)
                invoice.append(dict(a=a,hp=pair,cost=str(cost),n=n,interrupts=d))
            assert stream.read()==b'.\n'
        tick('audit')
    return invoice
def main(n):
    start=tick('audit',True);data=[]
    with ProcessPoolExecutor(int(n))as pool:
        for q in pool.map(batch,EDITS):
            data+=q
            print(len(data),q[0]['a'],round(time.monotonic()-start['clock'],1),flush=True)
    s={(r['a'],r['hp']):r for r in rows(D/'LONG.csv')}
    assert len(data)==len(s)==252
    for x in data:
        y=s[str(x['a']),x['hp']]
        assert x['cost']==y['cost']and x['n']==int(y['states'])
    table('RECOUNT',data)
    reader=W/'brief/f8_score.py'
    output=subprocess.check_output([sys.executable,'-B',reader,REF,D/'LONG.csv','--method','D21'])
    assert json.loads(output)['numeric_gate_only']
    put(D/'SCORE.json',output.replace(b'\r\n',b'\n'))
    log(H/'audit.json',dict(start=start,end=tick('audit'),entries=len(data)))
if __name__=='__main__':main(sys.argv[1])
