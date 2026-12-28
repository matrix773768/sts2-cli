"""Safety follow-up. Register fresh keys, run B/D, use only a pre-observation fee and a certified cap to route."""
from audit7 import *
from score7 import interval
N=1024
def keep(worst,paid_now):
    assert 0<=paid_now and 0<=worst
    return worst<=paid_now
def choose(b,d):
    h=cross(b,d)
    if h is None:return None,0,0,False
    original=b['T'][h];t=d['T'][h];lo,hi,worst=certinfo(d)
    assert lo>hi and original[14]==t[14]
    assert all(x[1:4]==y[1:4]and x[14]==y[14]for x,y in zip(b['T'][:h],d['T'][:h],strict=True))
    return h,worst,original[3],keep(worst,original[3])
def register():
    z=lock();pop=past('pool.gz');assert get('check/tails.json')['closed']==60
    banned={v[2]for v in z['grid']+past('lock.json')['grid']+prev('lock.json')['roster']['test']+get('debit/plan.json')['keys']}
    keys=[[i,k,makekeys(r,k,'ceiling'),r['master'],r['entry']]for k in range(N//128)for i,r in enumerate(pop)]
    assert len({u[2]for u in keys}-banned)==N
    trials=[]
    for ix in (925,1382,2701,2749):
        row=get(f'transfer/{ix}.gz')['games']
        trials.append(choose(row['E-B'],row['E-D'])[-1])
    assert trials==[True,False,False,True]
    assert keep(0,0)and keep(4,4) and not keep(5,4)
    assert elapsed7()+N*(.53+.42)/6*1.5+1000<14100
    plan=dict(keys=keys,script=digest(HOME/'cap7.py'),lock=digest(OUT/'lock.json'),at=now(),
       basis='Post hoc from historical joint arm tails. Fresh environment keys only. Same 128 masters, Historical DEV, not independent.',
       rule='At first E-D strict proof accept iff certified upper bound on worst payment <= current E-B payment before observation. On rejection retire and use pure E-B for remainder. No items guarantee.',
       check='Pair D and ceiling against B, all 1024 conditions, record realized loss, items, accepted count. No adaptive expansion, no suffix integration. Routing is offline from two checked traces, no timing claim for routed policy.')
    print(save('cap/plan.json',plan),plan['at'])
def plan_cap():
    lock();p=get('cap/plan.json')
    assert p['script']==digest(HOME/'cap7.py') and p['lock']==digest(OUT/'lock.json')and len(p['keys'])==N
    return p
def run():
    plan=plan_cap();pop=past('pool.gz');at=elapsed()
    def worker(w,items):
        with serve(TAG)as p:
            game(p,pop[0],0,param(),8)
            for ix in items:
                f=OUT/f'cap/sim/{ix}.gz'
                if f.exists():continue
                i,k,key,world,e=plan['keys'][ix];r=pop[i]
                assert world==r['master']and e==r['entry']and key==makekeys(r,k,'ceiling')
                v={a:start('dual'if a=='D'else 'tree',p,r,key,58)for a in rotate(['B','D'],ix)}
                policy=choose(v['B'],v['D'])
                save(f,dict(ix=ix,key=key,games=v,policy=policy))
                if ix%256==0:print(ix,round(elapsed()-at),watch())
    schedule(range(N),6,worker)
def review():
    plan=plan_cap();pop=past('pool.gz');out=[];stats=Counter();prices=defaultdict(list)
    with ref()as alt,old.serve('v1',MODELS)as v1,pilot.serve('c')as p6,serve(TAG)as p,old.serve('v35p')as tr:
        for ix,(i,k,key,world,e) in enumerate(plan['keys']):
            r=pop[i];entry=get(f'cap/sim/{ix}.gz')
            assert entry['key']==key and entry['ix']==ix and r['entry']==e
            b=entry['games']['B'];d=entry['games']['D']
            validate('E-B',b,['tree',58,0],stats);validate('E-D',d,['dual',58,0],stats)
            x=trace(tr,r,key,b);y=trace(tr,r,key,d)
            stats['games']+=2;stats['moves']+=len(flat(b))+len(flat(d))
            h,w,c,use=choose(b,d);assert [h,w,c,use]==entry['policy']
            if h is not None:
                assert x[:h+1]==y[:h+1]
                o=root(v1,r,x[h],58,0)
                assert b['T'][h][1:4]==[o['path'],o['l'],o['c']]
                fee,den,law=Reader(alt,r).segment(tuple(x[h]),path(b['T'][h]))
                assert fee==c and den==sum(law.values())
                if source(d)==6:q=inherited(p6,v1,alt,r,x[h],58,0,d,h,y)
                else:q=confirm(p,v1,alt,r,x[h],exact_low(),58,0,d['J7'][-1],(d,h,y))
                assert w==q['worst']and use==(c>=w)and F(q['guarantee'])>0
                if use:assert sum(a[3]for a in d['T'][h:])<=w<=c<=sum(a[3]for a in b['T'][h:])
                stats['confirmed']+=1;stats['accepted']+=int(use)
                out.append(dict(ix=ix,world=i,k=k,enc=r['enc'],decision=h,source=source(d),fee=c,top=w,
                    accept=int(use),guarantee=q['guarantee'],actual=b['B'][0][0]-d['B'][0][0]))
            for a,v in [('B',b),('D',d),('cap',d if use else b)]:
                prices[a].append((v['B'][0][0],v['B'][0][3],sum(z in DROP for z in flat(v)),flat(v)))
    assert stats['games']==2*N and stats['strict']==stats['confirmed']==len(out)
    result=[]
    for label in ('D','cap'):
        items=list(zip(prices['B'],prices[label]))
        diff=[a[0]-b[0]for a,b in items];vals=[sum(diff[i::128])/(N//128)for i in range(128)]
        if label=='cap':assert min(diff)>=0
        result.append(dict(name=label,n=N,changed=sum(a[3]!=b[3]for a,b in items),total=sum(diff),
            gain=sum(t>0 for t in diff),harm=sum(t<0 for t in diff),dose_delta=sum(b[1]-a[1]for a,b in items),
            discard_delta=sum(b[2]-a[2]for a,b in items),**interval(vals)))
    if out:table('CAP-SWITCH.csv',out)
    table('CAP.csv',result);save('check/cap.json',stats);print(stats,result)
if __name__=='__main__':
    for key in sys.argv[1:]:globals()[key]()
