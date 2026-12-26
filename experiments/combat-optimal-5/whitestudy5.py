"""Compute both sequential orders. Never allow a best-of-two decision
that inspects both triples before choosing the first reward."""
from whitepair5 import *
import evidence5
from fractions import Fraction as F
from math import comb
from genreport5 import rank
import deepoffer5,genstudy5
DOMAIN='wpairs'
def jobs():
    # One neutral option, then the 12 registered attack crossovers.
    return [(a,c)for a in [SKIP]+sorted(A0)for c in sorted(WHITE)if compatible(a,c)]
def context(a,c):
    return opened(initial(real(11353)),a,c,'AC')
def name(a,c):return '11353-'+a+'-'+c
def plan(tag):
    for k in ['generated/tests/wt2','diff/wt2']:
        assert not read(J/(k+'.json'))['bad']
    d=J/f'generated/sequence/{tag}'
    q=read(d/'test.json');assert not q['issues']
    assert all((d/f'{order}.gz').exists()for order in ('CA','AC'))
    for a,c in jobs():
        if a!=SKIP:assert q['cards'].get(a+'/'+c,0)+q['cards'].get(c+'/'+a,0)>0
        f=context(a,c);z=opened(initial(real(11353)),a,c,'CA')
        assert Game(f).code==Game(z).code and Game(f).init==Game(z).init
    store(J/f'reach/{DOMAIN}/plan.json',dict(jobs=jobs(),evidence=tag,panel='D0 11353, drink both at opening, order fixed, first selection before second observation',
        at=now(),snap=hashfile(HOME/'whitestudy5.py')))
    print(len(jobs()),now())
def run(j,n,secs):
    cfg=read(J/f'reach/{DOMAIN}/plan.json')
    assert cfg['snap']==hashfile(HOME/'whitestudy5.py')
    until=time.monotonic()+secs
    for a,c in cfg['jobs'][j::n]:
        key=name(a,c);file=J/f'reach/{DOMAIN}/{key}/end.json'
        if file.exists():continue
        f=context(a,c);g=Game(f);t=1;tr=[]
        budget=103000000 if a==SKIP else 35000000
        while t<=15:
            while ram()[1]<7700000000 and left()>4900 and time.monotonic()<until:time.sleep(13)
            if left()<=4900 or time.monotonic()>=until:return
            w=width5(g,t,0)
            if not w:break
            safe(14e9)
            item=layer(key,f,0,t,DOMAIN,budget,'white','wc'+str(w),3100000)
            tr.append((t,item['status']))
            if item['status']not in ['interval','lower','feasible']or item['solve']['nodes']>.85*budget:break
            t+=2 if t>=3 and item['solve']['nodes']<budget//8 else 1
        store(file,dict(at=now(),key=key,steps=tr))
        print(j,key,tr[-1],now(),flush=True)
def atlas():
    d={};items=[];hist=[]
    genstudy5.DATA=deepoffer5.HERE
    initial33=deepoffer5.load_rows()[0]['11353']
    for a,c in [(x,SKIP)for x in [*offered(AP),SKIP]]+jobs():
        if c==SKIP:
            f=genstudy5.conditional(initial33,a)
            key='11353-'+a
            assert Game(f).code==Game(context(a,c)).code and Game(f).init==Game(context(a,c)).init
            assert f['board']==context(a,c)['board']
            paths=['offer','arsenal','deeper33']
        else:f=context(a,c);key=name(a,c);paths=[DOMAIN]
        arr=[]
        for version in paths:
            for p in sorted((J/f'reach/{version}/{key}').glob('*/result.json')):
                x=evidence5.norm(p)
                assert x['root']==sha(raw(f))
                if x['signature']:assert hashfile(p.parent/read(p)['file'])==x['signature']
                arr.append(x)
        z=evidence5.combine(arr)
        hist.extend(arr);items.append(dict(attack=a,white=c,**z))
        d[a,c]=[F(z['lower']or 0),F(z['upper'])if z['upper']else None]
    return d,items,hist
@lru_cache(400)
def triples(kind):
    return tuple(itertools.combinations(sorted(menu0(kind)),3))
def expectation(kind,actions):
    assert SKIP in actions
    key=lambda k:(actions[k]is None,actions[k],k==SKIP,k)
    # Cross-check all combinations by the rank mass identity.
    hist=Counter()
    for v in triples(kind):hist[min([SKIP]+[c for c in v if c in actions],key=key)]+=1
    assert hist==rank(sorted(menu0(kind)),actions)
    if any(actions[k]is None for k in hist):return None,hist
    return sum(n*actions[k]for k,n in hist.items())/len(triples(kind)),hist
def recurse(d,order,j,both):
    kind=lambda c:AP if c=='A'else CP
    first,second=map(kind,order)
    records={};apriori={}
    for k in [*offered(first),SKIP]:
        eligible={}
        for h in [*offered(second),SKIP]:
            a,w=(k,h)if first==AP else (h,k)
            if both and compatible(a,w)or SKIP in [a,w]:
                eligible[h]=d[a,w][j]
        value,ctr=expectation(second,eligible)
        apriori[k]=value;records[k]=[str(value),ctr]
    v,hist=expectation(first,apriori)
    return v,dict(value=str(v),first=hist,second=records)
def report(pub=False):
    d,items,hist=atlas()
    print(Counter(x['proof']for x in items),len(hist),now(),flush=True)
    rows=[];details=[]
    for order in ['CA','AC']:
        for both in (False,True):
            an=[recurse(d,order,j,both)for j in (0,1)]
            (l,x),(u,y)=an;assert u is None or l<=u
            rows.append(dict(order=order,allow_pair=int(both),physical_menus=len(triples(AP))*len(triples(CP)),
                lower=str(l),upper=str(u),lo=float(l),hi=float(u)if u!=None else '',exact=int(l==u)))
            details.append(dict(order=order,pair=both,floor=x,ceiling=y));print(rows[-1],flush=True)
    if pub:
        sheet('WHITE',items);sheet('OFFERS',rows);publish('OFFERS-PROOF.json',details)
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='plan':plan(sys.argv[2])
    if cmd=='run':run(*map(int,sys.argv[2:]))
    if cmd in ['report','show']:report(cmd=='report')
