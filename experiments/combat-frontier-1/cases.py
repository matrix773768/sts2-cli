"""Counterfactual price sheets and probability checks. All labels stay offline."""
from history import *
letters='SDBCHIPRFV'
def cards(h):return tuple(h.count(k)for k in letters)
def state(hp,m,s,w,q,v,f,h,b,e=3,d=0):
    return (hp,m,s,w,q,v,f,*cards(h),*cards(b),e,d,0)
def q(c,obs,modes,level=2):
    return list(csv.reader(call(c,'query',12 if c<24 else 22,6 if c<24 else 7,level,modes,encode_all(obs)).splitlines()))
def cases():
    prices=[];choices=[];legal=[]
    for c,obs in [
        (1,[state(h,0,0,0,0,0,0,'SDDDB','SSSSDC')for h in (58,59)]),
        (2,[state(28,2,7,0,0,0,0,'SSSDD','SSDD'),state(58,0,0,0,0,0,0,'SSDDD','SSSDC'),state(28,0,7,0,0,0,0,'SSSDD','SSDD')]),
        (3,[state(h,0,0,0,0,0,0,'DDDHH','SSSSSDBC')for h in (58,59)]),
        (5,[state(32,1,0,0,0,0,0,'SSDDD','')]),
        (8,[state(48,0,0,0,0,0,0,'SDDDD','SSSSC')]),
        (24,[state(52,1,2,1,0,0,0,'SDDBC','S')])]:
        for typ,n,*r in q(c,obs,'A1,time,A2,clock,plan,plan0,demand,wideC,equal'):
            ss=obs[int(n)]
            base=dict(cell=c,case=int(n),hp=ss[0],hand=''.join(k*z for k,z in zip(letters,ss[7:17])),bag=''.join(k*z for k,z in zip(letters,ss[17:27])))
            if typ=='Q':choices.append(dict(**base,**dict(zip('mode action source forced optimum menu_floor quote pay output'.split(),r))))
            elif typ=='PRICE':prices.append(dict(**base,**dict(zip('lag action picked pay output cost miss penalized forced optimum'.split(),r))))
            elif typ=='RAW':legal.append(dict(**base,**dict(zip('action pay output block forced'.split(),r))))
    save(D/'PLANS.csv',prices);save(D/'CHOICES.csv',choices);save(W/'all-actions.csv',legal)
    # Finite-state activation opportunity: compare legal immediate preparation
    # against skipping it, with the same best continuation on each branch.
    table=[]
    for c in [17,21]:
        i,a,hps=config(c);opens=[x for x in rows(W/'L-cases.csv')if int(x['cell'])==c and x['which']=='OPEN' and x['mode']=='A1']
        states=[state(int(x['hp']),0,0,0,0,0,0,x['hand'],x['bag'])for x in opens]
        raw=collections.defaultdict(list)
        for typ,n,*r in q(c,states,'K8',2):
            if typ=='RAW':raw[int(n)].append((float(r[4]),r[0],int(r[1])))
        for hp,root in hps.items():
            allow=best=deny=net=0.;n=cnt=hurt=0
            for j,x in enumerate(opens):
                if hp!=int(x['hp'])or 'F'not in x['hand']:continue
                opt=min(raw[j]);block=min(z for z in raw[j]if 'f'not in z[1])
                prep=min(z for z in raw[j]if 'f'in z[1]);p=float(x['mass'])
                gain=block[0]-opt[0];assert gain>=-1e-7
                n+=1;cnt+=gain>1e-8;hurt+=(prep[0]-block[0]>1e-8)
                best+=p*gain;allow+=p;deny+=p*(prep[0]-block[0])
                net+=p*(prep[2]-block[2])
            table.append(dict(cell=c,hp=hp,mass=allow,openings=n,helps=cnt,harm_if_forced=hurt,gain_if_optional=best,force_minus_skip=deny,immediate_pay_delta=net))
    save(D/'PREP.csv',table)
def verify_openings():
    rr=rows(W/'M-cases.csv')
    raw=[x for x in rr if x['which']=='OPEN'and x['mode']=='A2']
    docs=rows(W/'bundle/pilot/reference.csv')
    op=[];need=F(0);total=F(0)
    for z in docs:
        c=1 if z['deck']=='D0' else 3
        x,=[r for r in raw if int(r['cell'])==c and r['hp']==z['hp']and r['hand']==z['hand']]
        v=F(z['expected_loss']);err=abs(float(x['value'])-float(v));assert err<1e-8
        op.append(dict(cell=c,hp=z['hp'],hand=z['hand'],exact=str(v),value=x['value'],err=err,optimal=x['optimal']))
    for x in rows(R/'docs/combat-optimal-3/OPENING.csv'):
        if x['a']!='7' or x['i']!='0' or x['hand'].count('H')!=2:continue
        p=F(x['joint']);total+=p
        if x['pick'].startswith('H'):need+=p
        r,=[v for v in op if v['cell']==3 and v['hand']==x['hand'] and v['hp']==x['root'].split('.')[1]]
        assert r['optimal'].startswith('h')==x['pick'].startswith('H')
    assert need/total==F(8,33) and len(op)==132
    print('132 max',max(x['err']for x in op),'HH strike',need/total)
    save(D/'OPENINGS.csv',op)
def levels():
    table=[]
    for tag in ['M','L','X','Matched']:
        data=rows(W/f'{tag}-cuts.csv')
        for dep in sorted(set(int(x['depth'])for x in data)):
            r=[x for x in data if int(x['depth'])==dep]
            table.append(dict(tag=tag,depth=dep,rows=len(r),max_reference_error=max(abs(float(x['ref_error']))for x in r),max_unfinished=max(float(x['resid'])for x in r)))
    save(D/'CUTS.csv',table)
    for tag in ['M','L','X','Matched']:
        rr=rows(W/f'{tag}-roots.csv')
        for x in rr:assert abs(float(x['regret'])-float(x['miss'])-float(x['rank']))<1e-8
        for x in rr:assert abs(float(x['trunc_diff']))<1e-8
    # Representative budget changes, maximum positive opening mass * change.
    rr=rows(W/'X-cases.csv');ix={(x['cell'],x['hand'],x['budget']):x for x in rr if x['which']=='OPEN'and x['mode']=='A2'}
    cases=[]
    for c in range(24,30):
        dif=[]
        for (j,h,b),x in ix.items():
            if int(j)!=c or b!='4':continue
            y=ix[j,h,'7']
            if y['chosen']==x['chosen']:continue
            gain=float(x['forced'])-float(y['forced'])
            dif.append(dict(cell=c,hand=h,prob=x['mass'],a4=x['chosen'],a7=y['chosen'],q4=x['forced'],q7=y['forced'],gain=gain,weight=gain*float(x['mass'])))
        cases.extend(dif)
    if cases:save(D/'BUDGET-FLIPS.csv',cases)
if __name__=='__main__':verify_openings();levels();cases()
