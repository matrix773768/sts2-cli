"""Second ledger reader. Work from raw event charges and integer weights, never the producer's ledger."""
from env4 import *
import control4 as ref
from statistics import mean
from fractions import Fraction as Fr
def run():
    pins();info=get('set01/info.json');alpha=str(info['alpha'])
    c=Counter();p=[];q=[];buckets=defaultdict(list);hh=hashlib.sha256();rate=defaultdict(list)
    for part in info['parts']:
        first=int(part.split('/')[1]);d=get(part+'.gz')
        assert digest(OUT/(part+'.bin'))==d['sha']
        it=iter(d['meta'])
        for k in range(first,first+256,16):
            for j,v in enumerate(get(f'fit01/{k}.gz')['data']):
                total,won,_,drinks=v['B'][0];assert won
                fees=[z[3]for z in v['T']];assert sum(fees)==total
                charged=offset=0
                for n,(t,h,law,weak)in enumerate(zip(v['T'],v['H'],v['P'],v['L'],strict=True)):
                    charged+=fees[n]
                    y=total-charged
                    menu=v['A'][offset:offset+h[2]];offset+=h[2]
                    a=menu[h[1]];c['roots']+=1
                    assert h[4:7]==t[1:4] and t[1:3]==a[19:21]and h[7]==t[22]
                    assert t[4]==h[1]and min(b[9]for b in menu)>=a[9]-1
                    assert t[19]==sum(weak[2::4])
                    seen=set()
                    for b in menu:
                        assert abs(sum(b[11:14])-10**12)<=2 and min(b[11:14])>=0
                        if len(menu)>1:assert abs(sum(b[17:19])-1000*b[9])<2000
                        if not b[10]:assert b[8]==b[9]
                        if b[5]:assert b[8]==b[9]==b[3]*10**9
                        c['candidates']+=1;c['installed']+=int(b[10]>0)
                        c['added']+=int(b[0]>=h[3])
                    if h[8]:
                        assert y==t[19]==0 and not law[0]
                        continue
                    no,idx,root,f,stored,shift,can=next(it)
                    assert (no,root,f,stored)==(k+j,n,t[19],y)
                    enabled=law[0]>0
                    if enabled:
                        assert a[1:3]==t[1:3]and a[3]==t[3] and a[10] and a[21]==len(law[2::3])
                        assert sum(law[3::3])==law[1] and len(set(law[2::3]))==a[21]
                        assert t[18]>=0 and law[2+3*t[18]]==t[17]
                        qsum=sum(weight*price for weight,price in zip(law[3::3],law[4::3],strict=True))
                        change=Fr(qsum-law[4+3*t[18]]*law[1],law[1]*10**9)
                        assert abs(float(change)-shift)<1e-10
                        assert abs(qsum/law[1]+a[3]*10**9-a[9])<3
                    else:
                        assert law==[0,0]and shift==0 and t[18]==-1
                        change=Fr(0)
                    c['live']+=1;c['law'+str(law[0])]+=1
                    adj=y+Fr(alpha)*change
                    c['negative']+=int(adj<0);c['GminusE']+=f-y
                    c['partial']+=int(t[1:3]!=a[1:3])
                    rate['shift'].append(float(adj-y))
                    if j==0:
                        key=f'{no}/{n}'
                        rows=[[str(g),f'{w}/{law[1]}',f'{price}/1000000000']for g,w,price in zip(law[2::3],law[3::3],law[4::3],strict=True)]
                        r=dict(key=key,eligible=enabled,alpha=alpha if enabled else '0',rows=rows)
                        plan=ref.prepare(**r)
                        p.append(raw(r));q.append(raw(dict(key=key,signature=plan.signature,group=str(t[17])if enabled else None,remaining=y,corrected=str(adj))))
                    if can:
                        c['paired']+=1
                        for tag,(other,goal,delta)in zip(['uniform','large'],can,strict=True):
                            b=menu[other]
                            assert b[10]and a[10]and a[4]!=b[4]and a[1:3]==a[19:21] and b[1:3]==b[19:21]
                            assert abs(a[12]-b[12])<=2*10**11 and all(abs(a[m]-b[m])<=25*10**10 for m in [14,15,16])
                            gold=ref.total_delta(b[3],Fr(b[9],10**9)-b[3],a[3],Fr(a[9],10**9)-a[3])
                            assert abs(goal+b[3]-a[3]-float(gold))<1e-9 and abs(delta-abs(b[9]-b[8])/1e9)<1e-9
                            c['pairs']+=1
                            rate[tag].append(delta)
                            if other in seen:continue
                            seen.add(other)
                            for label in ['all','added'if other>=h[3]else 'initial','end'if b[7]else 'draw'if b[6]else 'in_turn',
                                'big'if delta>=3 else 'ordinary','paid'if b[3]else 'no_fee']:
                                buckets[label].append([delta,b[9]/1e9,a[9]/1e9,b[10],b[12]/1e12,b[14]/1e12,b[15]/1e12,b[16]/1e12,h[2]])
                    hh.update(raw([no,n,y,f,str(adj),can]))
                assert offset==len(v['A'])
        assert next(it,None)is None
    assert all(c[a]==info['counts'][a]for a in ['live','negative','paired','GminusE'])
    assert len(buckets['all'])==info['counts']['extra']
    for name,arr in [('plans',p),('outcomes',q)]:save('checks/'+name+'.jsonl',b'\n'.join(arr)+b'\n')
    proof=ref.audit(OUT/'checks/plans.jsonl',OUT/'checks/outcomes.jsonl')
    meta=dict(counts=c,reference=proof,mean={k:mean(v)for k,v in rate.items()},sha=hh.hexdigest())
    print(meta);save('checks/labels.json',meta)
    table('SUPERVISION.csv',[dict(scope=k,n=len(v),**dict(zip(('correction_abs','alternative','chosen','stamp','grouped','reach1','reach2','reach3','width'),map(mean,zip(*v)))))for k,v in buckets.items()])
if __name__=='__main__':run()
