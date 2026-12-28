"""Read the immutable cap7 registration with a verifier allowing valid conservative upper bounds."""
from cap7 import *
def inspect_all():
    plan=plan_cap();pop=past('pool.gz');out=[];stats=Counter();prices=defaultdict(list)
    assert digest(OUT/'cap/plan.json')=='6beeb9351501a66f1376d905120cfedabc7859fdf14f35f39f35dd0f6d94a381'
    with ref()as alt,old.serve('v1',MODELS)as v1,pilot.serve('c')as p6,serve(TAG)as p,old.serve('v35p')as tr:
        for ix,(i,k,key,world,e) in enumerate(plan['keys']):
            r=pop[i];entry=get(f'cap/sim/{ix}.gz')
            assert entry['key']==key and entry['ix']==ix and r['entry']==e and world==r['master']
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
                top=q['worst']
                print(ix,source(d),w,top,c,use,q['guarantee'])
                # For legacy tables the physical maximum can be smaller than
                # the online cap. Retain exactly that original conservative cap.
                assert top<=w and (source(d)==6 or top==w) and use==(c>=w)and F(q['guarantee'])>0
                assert sum(a[3]for a in d['T'][h:])<=top
                if use:assert w<=c<=sum(a[3]for a in b['T'][h:])
                stats['slack']+=int(w>top);stats['confirmed']+=1;stats['accepted']+=int(use)
                out.append(dict(ix=ix,world=i,k=k,enc=r['enc'],decision=h,source=source(d),fee=c,top=w,verified=top,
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
if __name__=='__main__':inspect_all()
