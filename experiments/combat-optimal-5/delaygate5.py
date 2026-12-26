"""Exposure gate for optional attacks, isolated from the homogeneous Rust adapter."""
from timing5 import *
from signal5 import strip as stable
def eligible(f):
    b=f['board']
    if not b['potions']in [[KIND],['EnergyPotion',KIND]]:return False
    if set(dict(b['relics']))-{'BurningBlood','WingedBoots','GoldenPearl','Anchor'} or b['powers']or b['block']not in (0,10):return False
    if b['top']or b['bottom']or b['play']or b['discard']or b['exhaust']or b['choice']or len(b['hand'])!=5:return False
    if sorted(map(raw,keys(b)))!=sorted(raw(dict(c,cost=0)if c['kind']=='AscendersBane'and c['cost']==-1 else c)for c in f['deck']):return False
    if any(c['cost_modifiers']or c['affliction']!='None'or c['enchantments']or c['replay']or c['keywords']!='None'for c in f['deck']):return False
    if any(v['hp']!=v['max_hp']for v in b['enemies']):return False
    if FOES.get(ids(b),-1)not in (0,4,7,100,111,124):return False
    base=Counter({(0,0):5,(1,0):4,(2,0):1,(3,0):1})
    deck=Counter(tag(v)for v in f['deck'])
    if deck not in [base,base+Counter([(15,0),(12,0),(11,0)]),base+Counter([(13,1),(26,0),(28,1),(5,0)])]:return False
    u=Delayed(f);cmp.project(u.host,u.start,strip(f)[0]['board'])
    for k in catalog():u.cast(u.start,k)
    return True
def pilot(p,m,inp):
    log=[]
    def select(g,s,m,v,j,t):
        if OFFER in v and (not log or log[-1]!=t):
            # Start the turn by comparing all public outcomes, never the live draw.
            log.append(t);u=delay[0]
            prices={}
            for k in ['Skip',*catalog()]:
                game,x=u.cast(s,k)
                q=m.solve(game,x,1,3,1700000,100000)
                prices[k]=dict(value=q.get('lo'),nodes=q.get('nodes'),stop=q.get('stop'))
            skip=F(prices['Skip']['value']) if prices['Skip']['value']else None
            gain=None
            if skip is not None:
                gain=skip-law({k:F(z['value'])if z['value']else skip for k,z in prices.items()})
            data=dict(prices=prices,gain=str(gain))
            if gain is not None and (gain>=F(1,2)or t>=3 and gain>0):return OFFER,data
        else:data={}
        a,work=wider(g,s,m,[k for k in v if k not in [OFFER,PASS]],j)
        return a,dict(data,quote=work)
    delay=[]
    def readfirst(**kw):
        z=p(**kw)
        if not delay:delay.append(Delayed(z[0]))
        return z
    return loop(readfirst,m,inp,[],select,choose_now)
def qualify(k,domain,ver,tag,reps):
    safe(14e9)
    assert eligible(real(k,domain))
    inp=prefix(k,domain);rec=dict(k=k,domain=domain,at=now(),version=ver,jitter=[],verified=False)
    def trial():
        p=Probe('g3');m=Machine(ver);a=stamp(m)
        try:
            row=pilot(p,m,inp)
            b=stamp(m)
            return dict(row=row,cpu=b[1]-a[1],wall=b[0]-a[0],peak=b[2])
        finally:p.close();m.close()
    try:
        rec['first']=trial()
        rec['again']=trial()
        assert stable(rec['first']['row'])==stable(rec['again']['row'])
        rec['verified']=True
        p=Probe('g3');m=Machine(ver);rng=random.Random(355311)
        try:
            for i in range(reps):
                def choose(g,s,m,v,j,t):
                    if i==0 and PASS in v:return PASS,None
                    if i>1 and OFFER in v and t>=1+i%4:return OFFER,None
                    return rng.choice(v),None
                rec['jitter'].append(loop(p,m,inp,[],choose,lambda u,s,m,names:(rng.choice(['Skip',*names]),{})))
        finally:p.close();m.close()
        rec['passed']=True
    except (ValueError,AssertionError,KeyError,IndexError,TypeError,RuntimeError,OSError):rec['error']=traceback.format_exc()[-1100:]
    rec.update(end=now())
    store(f'delayed/{tag}/{domain}/{k}.gz',rec)
    row=rec.get('first',{}).get('row',{})
    print(k,row.get('loss'),row.get('dead'),[(t['turn'],t['pick'])for t in row.get('states',[])if 'pick'in t],len(rec['jitter']),rec.get('error','ok'),now(),flush=True)
def go(tag,ver,domain):
    from support5 import roots
    assert not read(J/'delayed/dl3.json')['bad']
    if domain=='transfer':
        from gate5 import locked
        assert locked()['adapter']==ver
    for k in roots(domain):
        if eligible(real(k,domain)):qualify(k,domain,ver,tag,12 if domain=='dev'else 10)
if __name__=='__main__':go(*sys.argv[1:4])
