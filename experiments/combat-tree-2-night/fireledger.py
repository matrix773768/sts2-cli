"""One- and multi-use audit, including the held actions of the shallow controller."""
from fireproof import *
import coldframe,csv
from collections import defaultdict
def native(dst='stove3,stove4',label='STOKE'):
    fam=sample();info=[];out=[]
    w=ready60()
    with closing(gates8.Probe('g3'))as cold,closing(Life())as life:
        for folder in dst.split(','):
            z=get(folder+'/plan.json')
            for k in z['keys'].split(','):
                r=fam[k];req=r['prefix']
                g=bind(r['frame'])if folder=='stove3'else admit60(r['frame'])
                for a in z['arms']:
                    guard();q=get(f'{folder}/{k}-{a}.gz')
                    cmd=[v['index']for v in q['steps']]
                    bare=cold(**req,actions=cmd)
                    obs=life(**req,actions=cmd,history=True);coldframe.prior(obs[0])
                    for x,y in zip(bare,obs,strict=True):assert x=={j:y[j]for j in x}
                    receipt=coldframe.audit(q,r['frame']|q['facts'],obs)
                    sizes=[]
                    for i,c in enumerate(q['steps']):
                        if c['a']!=first(g):continue
                        b=obs[i+1]['board'];hand=b['hand'];n=len(hand)
                        assert 1<=n<=4 and n==len(obs[i]['board']['hand'])-1
                        assert (c['num'],c['den'])==(1,78**n)
                        assert Counter(x['kind']for x in b['discard'])==Counter(x['kind']for x in obs[i]['board']['discard'])+Counter(Stoke=1)
                        assert reveal(q['steps'][i+1]['s'])==[x['kind']for x in hand]
                        info.append(dict(tag=z['tag'],key=k,room=r['room'],arm=a,index=i,hand=n,support=78**n,
                             position=index(hand),after=','.join(x['kind']for x in hand),num=c['num'],den=c['den']))
                        sizes.append(n)
                    out.append(dict(tag=z['tag'],key=k,room=r['room'],donor=r['donor'],arm=a,stoke=len(sizes),drawn=sum(sizes),**receipt))
    table(label+'-FIGHTS.csv',out);table(label+'-PLAYS.csv',info)
    print(len(out),len(info),sum(q['commands']for q in out))
def controller():
    stats=[];seen=set()
    for dst in ('stovetest2','stoveloop2'):
        z=get(dst+'/lock.json');s=Counter();p=Counter();d=Counter()
        for i,r in enumerate(z['items']):
            assert r['seed']not in seen;seen.add(r['seed'])
            v=get(f'{dst}/{i}.gz');assert v['ok'] and i==v['row']['i'];x=v['row']
            if dst=='stovetest2':
                s.update(x['grant'].split(','))
                if x['played']:p.update(x['played'].split(','))
                d['repeat']+=x['repeat'];d['n'+str(x['n'])]+=1
            else:
                s.update(x['names']);d['casts'+str(x['casts'])]+=1
                d['waves']+=x['casts']
        stats.append(dict(tag=z['tag'],conditions=len(z['items']),casts_seen=len(s),generated=sum(s.values()),
                          acted=sum(p.values()),kinds_acted=len(p),**d))
        print(stats[-1])
    table('STOKE-ORDERS.csv',stats)
def ranks():
    rows=[]
    data=list(csv.DictReader((DOC/'STOKE-SCAN.csv').open(encoding='utf8')))
    with service('v60')as h:
        for k,t in [('2385',0),('7625',1)]:
            init,s,_=read_start(k,t);a=1+4*init['code'][3::6].index(249)
            for arm in ('Tree','Dense'):
                v=quote2(h,init,replace(engines()[arm],depth=1,fuel=0),32,s)
                subset={int(z['candidate']):float(z['full'])for z in data if z['rank']==k and z['arm']==arm}
                assert set(subset)=={q[1]for q in v['F']if q[2]>>(8*(q[3]-1))==a}
                x={q[1]:q[-1]/1e9 for q in v['F']};y=x|subset
                i=min(x,key=x.get);j=min(y,key=y.get)
                l=min(subset,key=x.get);m=min(subset,key=y.get)
                rows.append(dict(key=k,arm=arm,stoke=len(subset),menu=len(x),committed=decode(v)['d1'],
                        picked=i,would_pick=j,picked_cost=x[i],after_cost=y[j],
                        first_stoke=l,best_stoke=m,regret_stoke=y[l]-y[m],best_stoke_cost=y[m]))
    table('STOKE-RANKS.csv',rows);print(rows)
def gaps():
    v=sample();w=ready60()
    out=[]
    for k,r in v.items():
        try:
            g=admit60(r['frame'])
            assert all(get(f'stove4/{k}-{a}.gz')['ok']for a in get('stove4/plan.json')['arms'])
            ok=True;reason=''
        except Exception as e:
            ok=False;reason=exc(e)
        out.append(dict(key=k,room=r['room'],area=r['area'],ok=int(ok),reason=reason))
    table('STOKE-GATES.csv',out)
    print(Counter((r['room'],r['ok'])for r in out))
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
