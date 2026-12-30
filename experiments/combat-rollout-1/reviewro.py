"""Independent Python reader of each calculation and all settlement receipts."""
from anchorsro import *
def util(x):
    assert type(x)is int and 0<=x<=255
    return x+48*(x>0)
def minimum(prices):return min(range(len(prices)),key=prices.__getitem__)
def verify_local(log,c):
    if log is None:return
    seq,cost,j,physical,k,pred=log
    assert 0<len(seq)==len(cost)==len(physical)<=3
    assert all(math.isfinite(v) and v>=0 for v in cost)
    assert all(0<=p<=1.000000001 for p in physical)
    assert minimum(cost)==j
    c.update(local_read=1,branches=k)
def verify_a(s,n,c):
    a=s['detail'];prices=[]
    for (prefix,law),f in zip(a['proof'],s['menu'],strict=True):
        if not law:
            assert f[5] and abs(f[1]*.001-prefix)<1e-7
            prices.append(prefix);continue
        assert abs(sum(v[0]for v in law)-1)<1e-8
        new=prefix
        for p,real,via,old,fresh in law:
            assert -1e-10<=real<=p+1e-10 and old>=0 and via>=0
            replacement=statistics.mean(fresh)if len(fresh)==n else old
            new+=p*via+(p-real)*old+real*replacement
            c.update(A_atoms=1,A_paid=len(fresh),A_live_mass=real,A_retained=p-real)
        prices.append(new)
    assert all(abs(x-y)<1e-7 for x,y in zip(prices,a['prices'],strict=True))
    assert s['j']==minimum(prices)
def audit(s,m,c):
    paths_=[z[0]for z in s['menu']]
    assert 0<=s['j']<len(paths_)and len(set(tuple(p)for p in paths_))==len(paths_)
    assert all(p and len(p)<=11 for p in paths_)
    a=s.get('detail')
    if a is None:
        verifyss.decision(s,c);return
    kind=m['mode'];assert a['kind']==kind
    c.update(custom=1)
    if kind==6:assert len(paths_[0])==1;return
    assert s['loaded']==1
    base=[z[1] for z in s['menu']]
    if kind in (7,8):
        assert s['j']==(0 if kind==7 else minimum(base))
        return
    if kind==5:verify_a(s,m['n'],c);return
    safe=minimum(base)
    assert a['safe']==safe
    if a.get('short'):
        assert s['j']==safe and (len(base)==1 or (s['menu'][safe][5] and s['menu'][safe][6]))
        c.update(short=1);return
    if a['bad']:
        assert s['j']==a.get('initial',safe)
        c.update(unsettled=1);return
    assert a['policy']==m['pi']
    assert len(a['early'])==m['n'] and len(a['book'])==m['k']
    scores=[0]*len(base)
    for k,(num,col)in enumerate(a['early']):
        assert num==k and len(col)==len(base)
        for j,(hp_,paid)in enumerate(col):
            assert paid>=0
            scores[j]+=util(hp_)
    ids=sorted(range(len(base)),key=lambda i:(-scores[i],base[i],i))[:2]
    assert ids==a['ids']and ids[0]==a['initial']
    if kind==3 and 'side'in a:
        p,q=a['side']
        w=[x+y+2*abs(x-y) for x,y in zip(p,q)]
        assert w==a['weight'] and a['at']==1+int(w[1]>w[0])
    if kind==2:assert a['at']==1
    if kind==4 and a.get('nomination'):verify_local(a['nomination'][2],c)
    end=[0,0];stats=[[0]*3 for _ in end]
    for k,(num,col)in enumerate(a['book']):
        assert k==num and len(col)==2
        for j,(hp_,paid,hit,legal,changed)in enumerate(col):
            assert 0<=changed<=legal<=hit<=1 and paid>=0
            end[j]+=util(hp_)
            for t,b in enumerate([hit,legal,changed]):stats[j][t]+=b
    assert stats==a['trigger']
    assert s['j']==ids[int(end[1]>end[0])]
    if kind==1:assert sum(map(sum,stats))==0
    if kind in (2,3):assert sum(v[0]for v in stats)==s['ro'][16]
    for j,l,path,route in a['examples']:
        assert j==a['at'] and path and route
        if l:
            verify_local(l,c)
            assert l[0][l[2]][0]==route and l[-1]==path[0]
    c.update(pairs=len(a['book']),discovery=m['n']*len(base),complete=1,flips=int(ids[0]!=s['j']))
def verify_result(z,m,c):
    assert z['settled']>=0 and z['won']==(z['settled']>0)
    assert z['paid']==sum(z['fees']) and len(z['fees'])==len(z['tape'])
    assert z['drink']>=0 and z['discard']>=0
    verifyss.cold.settlement(z)
    if z['arm']=='P':return
    assert z['arm']=='H'
    queue=[]
    assert z['tape']==[x['a'] for x in z['rows']]
    for row in z['rows']:
        s=row['s']
        if s:
            assert not queue
            audit(s,m,c)
            queue=s['menu'][s['j']][0][:]
        assert row['a']==queue.pop(0) and row['queue']==len(queue)
        if row['reveal']:assert not queue
    assert not queue
def panelcheck(label):
    c=Counter()
    for f in sorted((OUT/'path'/label).glob('*.gz')):
        x=read(f);menu=None
        for name,v in x['runs'].items():
            m=x['methods'][name]
            s=v['s'];audit(s,m,c)
            if menu is None:menu=paths(s)
            assert paths(s)==menu and menu[s['j']][0]==v['a']
            assert v['wall']>=v['ns']>0
            c.update(roots=1)
    info(label,c)
    return c
if __name__=='__main__':
    for label in sys.argv[1:]:panelcheck(label)
