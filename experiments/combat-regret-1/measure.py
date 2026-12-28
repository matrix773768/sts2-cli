"""All values in exact integer quanta. No infinity sentinel may enter a sum."""
from lab import *
def hp(u):return '' if u==INF else u/Q
def diff(u,l):
    if u==INF:return INF
    return max(0,u-l)
def add(a,b):return INF if INF in (a,b)else a+b
def point(q,z,h=-1):
    s=z['RS'][h];i=s[0];n=q['n']
    m=z['RC'][i*n:(i+1)*n];a=q['idx'];b=m[a];assert b[2]==q['c']*Q
    net=min(range(n),key=lambda j:q['a'][j][8])
    # Terminal payments remain exact, censored outcomes retain lower endpoints.
    L=s[3];MH=min(x[6]for x in m);U=min(s[4],MH);ML=max(L,min(x[5]for x in m))
    B=max(b[5],L);H=b[6];assert L<=U<=MH<=H and L<=ML<=MH and B<=H
    independent=diff(B,MH)
    sl=max(independent,max(x[7]for x in m));su=min(diff(H,ML),max(x[8]for x in m))
    gl=diff(ML,U);gu=diff(MH,L)
    lower=max(diff(B,U),sl+gl);upper=min(diff(H,L),add(su,gu))
    su=min(su,diff(upper,gl));gu=min(gu,diff(upper,sl))
    if su!=INF:gl=max(gl,diff(lower,su))
    if gu!=INF:sl=max(sl,diff(lower,gu))
    assert 0<=sl<=su and 0<=gl<=gu and sl+gl<=lower<=upper<=add(su,gu)
    # Improvement over the first static minimum on this *same* candidate list.
    saved=harm=0
    if net!=a:
        saved=diff(max(L,m[net][5]),H)
        harm=max(m[net][7],diff(B,m[net][6]))
    return dict(L=L,U=U,ML=ML,MH=MH,B=B,H=H,gl=gl,gu=gu,sl=sl,su=su,reg=lower,cap=upper,
        improve=saved,harm=harm,static=net,pick=a,novel=sl>independent,overlap=sum(y[9]>0 for y in m)-1,
        width=b[4],law=b[3],omitted=sum(x[3]==0 for x in m),positive=sum(1 for x in m if x[6]<INF),
        plain=diff(H,ML),unchanged=int(net==a),disagree=int(q['a'][a][8]>q['a'][net][8]+1),
        closed=int(U==L),finite=int(upper<INF),cert=int(upper==0),near=int(upper*10<=Q),mistake=int(lower>0),
        exact=int(upper==lower),big=int(lower>=Q),dual=int(sl>0 and gl>0),calls=s[6],rows=s[9],spilled=s[10],blocked=s[13],
        effort=s[16],states=s[14],lower_checks=s[17],upper_checks=s[18],draw_checks=s[20],elapsed=sum(y[22]+y[23]for y in z['RS'][:i+1])/1e6)
def auditrun(run,subset=None):
    plan=get(f'{run}/plan.json');g=plan['g'];pop=rows(g)
    for j in range(plan['n'])if subset is None else subset:
        q,rr=read(g,j);r=pop[q['i']]
        pack=get(f'{run}/{j}.gz')
        assert pack['record']==digest(OUT/f'inputs/{g}/{j}.gz')and len(pack['results'])==len(rr)
        turn=1;left=q['v']['B'][0][0]
        for i,(x,u)in enumerate(zip(rr,pack['results'])):
            head=dict(ix=j,i=q['i'],k=q['k'],enc=r['enc'],j=i,turn=turn,menu=x['n'],only=x['only'],choice=x['choice'],cost=x['c'],left=left)
            yield head,x,u
            turn+=x['turn'];left-=x['c']
        assert not left
def describe(run):
    plan=get(f'{run}/plan.json');data=list(auditrun(run))
    for h,_ in enumerate(plan['ladder']):
        a=[point(q,z,h)for hd,q,z in data];root=[y for (hd,_,_),y in zip(data,a)if hd['j']==0]
        print(h,len(a),{k:sum(x[k]for x in a)for k in 'closed finite cert near mistake exact big overlap novel disagree calls states'.split()},
         'total L,sel,gen,rootL,solved roots,rootU,sec',*(round(sum(x[k]for x in a)/Q,5)for k in ('reg','sl','gl')),round(sum(x['L']for x in root)/Q,5),sum(x['closed']for x in root),sum(x['U']<INF for x in root),round(sum(x['elapsed']for x in a)/1e3,2))
    groups=defaultdict(Counter)
    for hd,q,z in data:
        a=point(q,z)
        c=groups[min(hd['turn'],4)]
        c.update(n=1,cert=a['cert'],finite=a['finite'],lo=a['reg']/Q,upper=a['cap']/Q if a['finite']else 0,elapsed=round(a['elapsed']))
        if a['mistake']:print(hd['ix'],hd['j'],hd['enc'],hp(a['reg']),hp(a['cap']),hp(a['sl']),hp(a['gl']))
    print(groups)
if __name__=='__main__':describe(sys.argv[1])
