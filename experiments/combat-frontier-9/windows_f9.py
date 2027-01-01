"""Historical and held constructed contracts, deterministic equivalence and wall cost."""
from supply9 import *
from lock_f9 import MAIN
import families9
from lock8 import f4
OLD=rows(D.parent/'combat-frontier-7/HAND.csv')
ARMS={'D0':OFF,'D1':MAIN,**{f'U{i}':(i,i,i,2)for i in (3,4,5,6,8,12,16)},'exact':None}
def request(i,pin,order):
    if i<len(OLD):
        r=OLD[i]
        seq=[wire.Card(1,6),wire.Card(1,0,5),wire.Card(2,0,30),wire.Card(2,8,expose=2)]
        bag=[0]*int(r['s'])+[1]*int(r['d'])+[2]*int(r['k'])+[3]*pin
        fee=0;active=bag
        q=dict(hp=(int(r['hp'])-21,0),pressure=[(int(r[x]),0,0,0,0)for x in 'xy'],v=(pin,0))
        top=[3]*pin;bot=[]
    else:
        side=CASES[i-len(OLD)]['ends'][pin]
        seq=[wire.Card(*v)for v in families9.cards]
        bag,active,top,bot,fee=[side[k]for k in ('bag','active','top','bot','fee')]
        q=dict(hp=(side['hp'],0),pressure=[(a,0,0,0,0)for a in side['due']])
    ix=list(range(len(seq)))
    if order==1:ix[0],ix[1]=ix[1],ix[0]
    if order==2:ix.reverse()
    if order==3:
        import random
        random.Random(900132).shuffle(ix)
    conv=lambda x:[ix.index(v)for v in x]
    line=wire.line(tuple(seq[j]for j in ix),active=wire.pack(conv(active)),bag=wire.pack(conv(bag)),top=conv(top),
        bottom=conv(bot),samples=2,tail=0,fixed=0,**q)
    if order==0 and i<len(OLD):assert line==f4(OLD[i],pin,2)
    return line,fee
def run():
    global CASES
    verify('RANK');CASES=get(W/'cases.json')
    for name,start,count in [('hist',0,len(OLD)),('fresh',len(OLD),len(CASES))]:
        if (W/f'{name}.gz').exists():continue
        orderings=list(itertools.product(range(4),['D0','D1']))+[(0,k)for k in ARMS if k not in ('D0','D1')]
        data=[];clock=[]
        with closing(Client())as pipe:
            for rev in (0,1):
                for order,mode in orderings[::1-2*rev]:
                    draw=ARMS[mode];pipe.memo.clear();clock0=time.perf_counter_ns()
                    rows0=[]
                    for i in range(start,start+count):
                        prices=[];metrics=[]
                        for pin in (0,1):
                            s,fee=request(i,pin,order)
                            if draw==None:
                                tokens=s.split();tokens[13]='0';s=' '.join(tokens)+'\n'
                            else:s=config(s,draw)
                            u=pipe.ask(s)
                            prices.append(u[0]+fee);metrics.append(u[1:])
                        rows0.append((prices,metrics))
                    clock.append(dict(group=name,rev=rev,order=order,mode=mode,ns=time.perf_counter_ns()-clock0))
                    if rev==0:data.append(dict(order=order,mode=mode,rows=rows0))
                    else:assert next(r for r in data if r['order']==order and r['mode']==mode)['rows']==rows0
                    guard()
        log(W/f'{name}.gz',dict(data=data,cost=clock,cold=pipe.cold))
def price():
    exact=get(W/'prices/unseen.json')
    cases=get(W/'cases.json')
    pairs=[(i,j)for i,a in enumerate(OLD)for j,b in enumerate(OLD)if float(a['truth'])>0>float(b['truth'])and a['x']==b['y']and a['y']==b['x']and all(a[t]==b[t]for t in ('hp','hand','s','d','k'))]
    assert len(pairs)==52
    unique={}
    for i,j in pairs:unique[tuple(OLD[i][k]for k in ('hp','hand','s','d','k','x','y'))]=(i,j)
    sig=lambda x:int(x>1e-8)-int(x< -1e-8)
    report=[];detailed=[];times=[]
    for name in ['hist','fresh']:
        save=get(W/f'{name}.gz');times.extend(save['cost'])
        answers={}
        for r in save['data']:
            k=r['mode'];o=r['order'];vals=[]
            for i,(v,metrics) in enumerate(r['rows']):
                if name=='hist':truth=float(OLD[i]['truth']);g='old'
                else:
                    a,b=map(F,exact[i]['cost']);truth=float(a-b);g=cases[i]['group']
                    if k=='exact':assert max(abs(v[0]-float(a)),abs(v[1]-float(b)))<1e-8,(i,v,float(a),float(b))
                x=v[0]-v[1]
                if k=='exact':assert abs(x-truth)<1e-8
                if o==0:answers[k,i]=x
                z=dict(panel=name,family=g,ix=i,order=o,arm=k,truth=truth,estimate=x,left=v[0],right=v[1],ae=abs(x-truth),
                   truthSign=sig(truth),sign=sig(x),changed=int(sig(x)!=sig(answers[k,i])),nodes=sum(l[0]for l in metrics))
                detailed.append(z);vals.append(z)
            for group in ['all']+([]if name=='hist'else sorted(set(x['family']for x in vals))):
                items=[x for x in vals if group=='all'or x['family']==group]
                strict=[x for x in items if x['truthSign']]
                def flips(pairs):return sum(vals[i]['sign']==1 and vals[j]['sign']==-1 for i,j in pairs)if name=='hist'else ''
                s=dict(panel=name,family=group,arm=k,order=o,n=len(items),strict=len(strict),right=sum(x['truthSign']==x['sign']for x in strict),
                    falseTie=sum(not x['sign']for x in strict),wrong=sum(x['truthSign']*x['sign']<0 for x in items),trueTie=sum(not(x['truthSign']or x['sign'])for x in items),
                    flip=flips(pairs),distinctFlip=flips(unique.values()),mae=st.fmean(x['ae']for x in items),
                    regret=st.fmean(abs(x['truth'])if (x['sign']>0)!=(x['truthSign']>0)else 0 for x in items),
                    changed=sum(x['changed']for x in items),ms=st.fmean(t['ns']for t in save['cost']if t['order']==o and t['mode']==k)/1e6 if group=='all' else '')
                report.append(s)
                if group=='all' and (o==0 or k=='D1'):print(name,k,o,s['right'],s['flip'],round(s['mae'],4),s['changed'],round(s['ms'],1))
    table('WINDOW',report);table('WINCOST',times);log(W/'priced/windows.gz',detailed)
    table('DCASE',[x for x in detailed if x['panel']=='hist'and x['ix']==256])
if __name__=='__main__':(run if sys.argv[1]=='run'else price)()
