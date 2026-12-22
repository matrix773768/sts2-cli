"""Candidate interpreter for one-turn plans. No game bridge calls, hidden state or true routes."""
from lab import *
from itertools import permutations,product
GAME=D/'turn'
# Event ids. 0 raw attack packet, 1 block grant, 2 removal, 3 completion
# A rule is null, direct packet increment, or a triggered packet.
KERNELS=[(-1,-1,-1),(0,0,0),(0,1,1)]+[(1,src,out)for src in range(4)for out in range(2)]
FORMS=list(permutations((0,1,2)))
def advance(x,a,m,mode='chain'):
    code,cost,hit,guard,burn,hits=a
    en,hp,armor,block=x[:4]
    amounts=x[4:9]
    assert en>=cost and hp>0
    delta=m['buff'].get(str(code),(0,0,0,0)) if mode!='print'else (0,0,0,0)
    addons=[0,0];entries=[[] for _ in range(4)]
    if mode!='print':
        for j,(kind,src,dst) in enumerate(m['effects']):
            if not amounts[j]:continue
            if kind==0:addons[src]+=amounts[j]
            if kind==1:entries[src].append((j,dst,amounts[j]))
    # Root effects are known from face value and declared hit count.
    pending=[(kind,w,0)for kind in (*m['order'],3)for w in ([hit]*hits,[guard] if guard else [],[1]*burn,[1])[kind]][::-1]
    while pending:
        kind,amt,seen=pending.pop()
        if not hp and mode!='additive':break
        if not seen and kind<2:amt+=addons[kind]
        if kind==0:
            lost=min(armor,amt);armor-=lost
            hp=max(0,hp-amt+lost)
        if kind==1:block+=amt
        if seen and mode!='chain':continue
        for j,out,v in reversed(entries[kind]):
            if not (seen>>j)&1:pending.append((out,v,seen|1<<j))
    return (en-cost,hp,armor,block,*[x[i+4]+delta[i]for i in range(4)],x[8])
def model(rows):
    # Memorize only deltas directly measured at the ability-card interface.
    buff={}
    for key,a,x,g,i,y in rows:
        delta=tuple(v-u for u,v in zip(x[4:8],y[4:8]))
        if any(delta):
            code=str(a[0])
            assert code not in buff or buff[code]==delta
            buff[code]=delta
    experiments=[]
    for order in FORMS:
        m=dict(order=order,buff=buff,effects=[KERNELS[0]]*5)
        def loss(g):
            error=0;mae=0
            for _,a,x,h,i,y in rows:
                if h!=g:continue
                t=advance(x,a,m)
                error+=int(tuple(y)!=t[:8])
                mae+=sum(abs(u-v)for u,v in zip(t[:8],y))
            return error,mae
        n,w=loss(0);ties=[]
        for j in range(5):
            trials=[]
            for k,h in enumerate(KERNELS):
                m['effects'][j]=h
                trials.append((*loss(j+1),k))
            miss,dist,sel=min(trials)
            ties.append([i for a,b,i in trials if (a,b)==(miss,dist)])
            m['effects'][j]=KERNELS[sel]
            n+=miss;w+=dist
        experiments.append(dict(n=n,mae=w,order=order,ties=ties,**{k:v for k,v in m.items() if k!='order'}))
    return min(experiments,key=lambda z:(z['n'],z['mae'],sum(max(t[0]+1,0)for t in z['effects']),z['order'])),experiments
def utility(x,root,threat):
    # damage net of armor minus twice a declared block shortfall, waived after lethal
    return root[1]-x[1]-(2*max(0,threat-x[3]) if x[1]>0 else 0)
def solve(x,cards,threat,weights,mode):
    pred={}
    def walk(route,x0):
        pred[route]=(utility(x0,x,threat),x0[:8])
        if x0[1]==0:return
        for i,a in enumerate(cards,1):
            if (str(i)not in route)and a[1]<=x0[0]:
                walk(route+str(i),advance(x0,a,weights,mode))
    walk('',x)
    return pred
def teach():
    rows=unpack(GAME/'examples.gz')
    outcomes=[]
    for n in (1,2,3,4):
        pick=[r for r in rows if r[4]<n]
        m,table0=model(pick)
        put(GAME/('learned%d.json'%n),dict(entries=len(pick),hypotheses=table0,chosen=m,form=KERNELS))
        for row in table0:
            outcomes.append(dict(samples=len(pick),priority=''.join(str(j)for j in row['order']),wrong=row['n'],mae_sum=row['mae'],ties=str(row['ties']),rules=str(row['effects']),selected=int(m==row)))
        print(len(pick),m['n'],m['order'],m['effects'],m['ties'])
    table('turn-learning',outcomes)
if __name__=='__main__':
    with job('turn-teach'):teach()
