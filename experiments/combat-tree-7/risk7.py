"""Read back marginal tails with an explicit integer support, and re-audit the fee filter from primary action receipts."""
from numeric7 import *
def verify():
    pins()
    costs=defaultdict(dict);summ=Counter();rows=[]
    for row in tab('MASS.csv'):
        x=costs[row['ix'],row['arm'],row['rule']]
        i=int(row['paid']);assert i not in x
        x[i]=F(row['mass'])
    for row in tab('MASS.csv'):
        x=costs[row['ix'],row['arm'],row['rule']]
        assert F(row['tail'])==1-sum(p for k,p in x.items()if k<int(row['paid']))
    guarantees={(x['ix'],x['name'].split('-')[0]):x for x in tab('CONDITIONAL.csv')if x['name'].endswith('-D')}
    counters=get('check/tails.json')
    assert len(costs)==121 and counters['atoms']==len(tab('MASS.csv'))
    cases=get('value/tasks.gz')['cases']
    for t in tab('TAIL.csv'):
        ix,a=t['ix'],t['arm'];r=guarantees.pop((ix,a))
        b=costs.get((ix,a,'B'));d=costs[ix,a,'D']
        assert bool(b)==bool(r['gain'])==bool(int(t['known']))
        for n,x in [('old',b),('new',d)]:
            if not x:continue
            assert min(x)>=0 and min(x.values())>0 and sum(x.values())==1
            assert sum(p*j for j,p in x.items())==F(t[n])==F(r['new'if n=='new'else 'resolved'])
            assert max(x)==int(t[n+'_worst'])
            assert sum(p for j,p in x.items()if j<int(t[n+'_p95']))<F(95,100)
            assert sum(p for j,p in x.items()if j<=int(t[n+'_p95']))>=F(95,100)
        if b:
            gap=F();cdf=F()
            for i in range(max(max(d),max(b))+1):
                cdf+=b.get(i,0)-d.get(i,0);gap=max(gap,cdf)
            assert cdf==0 and gap==F(t['peak_excess']) and (gap==0)==bool(int(t['dominates']))
            summ['dominates']+=int(gap==0);summ['closed']+=1
            summ['worse_95']+=int(int(t['new_p95'])>int(t['old_p95']))
            summ['worse_max']+=int(max(d)>max(b))
        summ['calls']+=1
        v=get(f'transfer/{ix}.gz')['games'];h=cases[r['case']]['h']
        base=v[a+'-B'];joint=v[a+'-D']
        c=base['T'][h][3];origin=joint['T'][h][4]
        w=joint['J'][-1][9]if origin==6 else joint['J7'][-1][17]
        assert w>=max(d)and base['T'][h][14]==joint['T'][h][14]
        if w<=c:assert b and max(d)<=c<=min(b)and int(r['paid'])>=0
        rows.append(dict(ix=ix,arm=a,origin=origin,fee=c,worst=w,allow=int(w<=c),paid=r['paid'],minimum=r['minimum']))
    assert not guarantees and all(counters[k]==v for k,v in summ.items())
    assert digest(OUT/'cap/plan.json')=='6beeb9351501a66f1376d905120cfedabc7859fdf14f35f39f35dd0f6d94a381'
    q=get('cap/plan.json');assert digest(HOME/'cap7.py')==q['script']
    totals={};receipts={(int(s['ix'])):s for s in tab('CAP-SWITCH.csv')}if (DOC/'CAP-SWITCH.csv').exists()else {}
    for ix,key in enumerate(q['keys']):
        t=get(f'cap/sim/{ix}.gz')
        assert key[2]==number('tree7','ceiling',key[4],ix//128)==t['key']
        b=t['games']['B'];d=t['games']['D']
        h=next((i for i,u in enumerate(d['T'])if u[4]!=0),None)
        eligible=False
        if h is not None:
            e=receipts.pop(ix);s=d['T'][h][4];c=b['T'][h][3]
            w=d['J7'][-1][17]if s in (1,5)else d['J'][-1][9]
            assert int(e['decision'])==h and w==int(e['top'])and int(e['fee'])==c
            eligible=(w<=c)
            assert int(e['accept'])==eligible
            summ['cap_applied']+=int(eligible)
        def read(v):
            codes=b''.join(u[1].to_bytes(u[2],'little')for u in v['T'])
            return sum(u[3]for u in v['T']),codes,sum(x in {82,84,85,86,87,92,94,95,96,97,118,119}for x in codes),sum(x in {83,91}for x in codes)
        a=read(b);u=read(d)
        for name,k in [('D',u),('cap',u if eligible else a)]:
            totals.setdefault(name,[]).append((a[0]-k[0],int(a[1]!=k[1]),k[2]-a[2],k[3]-a[3]))
    assert not receipts
    for t in tab('CAP.csv'):
        v=totals[t['name']]
        assert len(v)==int(t['n'])==1024
        x,y,d,g=zip(*v);lo,hi=ci([sum(x[i::128])/8 for i in range(128)])
        for name,z in dict(total=sum(x),mean=sum(x)/1024,changed=sum(y),dose_delta=sum(d),discard_delta=sum(g),
            gain=sum(a>0 for a in x),harm=sum(a<0 for a in x),low=lo,high=hi).items():require(t[name],z)
    assert summ['cap_applied']==get('check/cap.json').get('accepted',0)
    table('CEILING.csv',rows);save('check/risk.json',summ);print(summ)
if __name__=='__main__':verify()
