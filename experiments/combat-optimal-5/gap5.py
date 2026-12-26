"""Offline conditional costs after all three policies have been executed. No online caller."""
from opt import *
from quote4 import Query
def select():
    assert (J/'primary.json').exists()
    rows=list(spec.read(DOC/'RESULTS.csv'));tm=list(spec.read(DOC/'MEASURES.csv'))
    def delta(k):return int(rows[k]['p_loss'])-int(rows[k]['x_loss'])
    n=range(len(rows))
    pick={max(n,key=delta):'best',min(n,key=delta):'worst'}
    tail=max((k for k in n if int(rows[k]['i'])in (7,19)),key=lambda k:float(tm[k]['x_wall']))
    pick[tail]=pick.get(tail,'')+'tail'
    trend=Counter();out=defaultdict(list)
    for k,r in enumerate(rows):
        i,_,_,s,a=spec.key(r)
        if a==0:trend[i]+=1
        scope='sample'if trend[i]<=4 and a in (0,1,4,10)else ''
        if k in pick:scope+='+'+pick[k]
        if scope:out[i,a].append((scope,s,k//7))
    assert sum(scope.startswith('sample')for group in out.values()for scope,s,ix in group)==64
    for i,s in zip(ORDER,itertools.islice(masters('development'),4)):out[i,0].append(('dev-fallback',s,-1))
    return out
def extract(i,a,items):
    n=0;z=[];qs={}
    lab=Lab()
    t=next(int(v['t'])for v in spec.read(D/'MATRIX.csv')if (int(v['i']),int(v['a']))==(i,a))
    matrix=DP('k'+str(width(a,t)))
    start=tick(matrix.p);fresh=True
    for scope,s,ix in items:
        n=seed(s,i,a)
        group=read(J/f'calibration/{n}.gz')if ix<0 else read(J/f'blind/{ix:04}.gz')['entries'][DECK.index(a)]['logs']
        for arm in 'PWX':
            x=group[arm]
            frames=lab(seed=n,init=True,actions=x['tape'])
            assert x['digest']==sha(raw(frames))
            cnt=Counter();r,l,h=replay(n,frames,cnt);turn=1;after=False
            for off,st,act,pay in h:
                rem=max(1,t-turn+1)
                if rem not in qs:
                    qs[rem]=Query(i,a,rem,matrix,int(fresh))
                    fresh=False
                y=qs[rem].row(x,frames,off,st,act,pay,{})
                z.append(dict(scope=scope,i=i,a=a,master=s,arm=arm,off=off,turn=turn,after_draw=int(after),fallback=int(x['record'].get('fallback',False)),depth=rem,
                    segment=show(act),guide=show(y['opt']),immediate=pay,chosen_lo=y['Q'][0],chosen_hi=y['Q'][1],V_lo=y['value'],V_hi=y['upper'],gap_lo=y['lo'],gap_hi=y['hi'],exact=int(y['resolved']),index=ix))
                turn+=act[-1]=='E';after=act[-1]!='E'
    bill=elapsed(start,matrix.p);matrix.close();lab.close()
    for q in qs.values():q.close()
    return dict(rows=z,bill=bill,depth=t)
def execute(keys):
    for (i,a),v in select().items():
        p=J/f'gap/{cell(i,a)}.gz'
        if p.exists()or str(i)not in keys:continue
        safe(9e9)
        x=extract(i,a,v)
        store(p,x);print(i,a,len(x['rows']),x['bill'],now(),flush=True)
def report():
    rows=[r for k in select()for r in read(J/f'gap/{cell(*k)}.gz')['rows']]
    out=[]
    for arm in 'PWX':
        for name in ('first','draw','turn','all','directed'):
            def keep(x):
                if name=='directed':return x['scope']=='dev-fallback'
                if not x['scope'].startswith('sample'):return False
                return name=='all'or name==('first'if x['off']==0 else 'draw'if x['after_draw']else 'turn')
            v=[x for x in rows if x['arm']==arm and keep(x)]
            n=4 if name=='directed'else 64
            out.append(dict(arm=arm,category=name,fights=n,segments=len(v),exact=sum(x['exact']for x in v),
                optimal=sum(x['gap_hi']=='0'for x in v),positive=sum(F(x['gap_lo'])>0 for x in v),
                low=sum(float(F(x['gap_lo'])) for x in v)/n,high=sum(float(F(x['gap_hi']))if x['gap_hi']!='inf'else math.inf for x in v)/n))
    sheet('GAPS',rows);sheet('GAP-GROUPS',out);print(len(rows),out[-5:],now())
if __name__=='__main__':
    if sys.argv[1]=='report':report()
    else:execute(sys.argv[1:])
