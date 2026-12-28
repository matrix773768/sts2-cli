"""Account only for continuously executed, verified native episodes.
A new record does not inherit an old completion or come from a label search."""
from normal import *
from collections import Counter
import re

def detail(r,v):
    b=r['frame']['board']
    features=Counter();cards=Counter()
    paid=0;active=None
    for x in v.get('steps',[]):
        a=x['a'];f=x['frame'];s=x['s']
        if 'paid' not in x:
            assert not v['ok']
            break
        charge=sum(max(0,h-k) for h,k in f['paid'])
        assert charge==x['paid'] and 0<x['num']<=x['den']
        paid+=charge
        if x['detail'].startswith('PlayCard'):
            j=int(re.findall(r'hand_idx: (\d+)',x['detail'])[0])
            card=b['hand'][j];name=card['kind']
            cards[name]+=1
            if name=='DualWield':
                admit=any(c['card_type'] in ('Attack','Power')for c in b['hand'])
                features['copy']+=int(admit)*(1+card['level'])
            if active==name and a in [88,89,90,93,120]:
                features['free']+=1
                active=None
        if a==0:active=None
        if 'law'in x:
            pot=b['potions'][0 if a==82 else 1]
            d,n,*values=x['law']
            assert pot in market.MARKET and d==x['den']and x['num']==1
            assert d==[17550,124950][market.MARKET.index(pot)]
            assert len(values)==2*n and sum(values[1::2])==d
            features['drink']+=1;features['second']+=int(a==87)
            features['tickets']+=d;features['groups']+=n
            assert f['board']['choice']
        if s[27]==18 and s[139]>=96:
            assert 98<=a<=101
            if a==101:features['skip']+=1
            else:
                active=b['choice']['options'][a-98][0]
                assert market.cards()[s[139+a-98]][0]==active
                features['pick']+=1
        if a==0 and s[49] and v['initial']['code'][0] in (120,202):
            features['petEnd']+=1
        b=f.get('board')
    if v['ok']:
        assert paid==v['paid']
        assert features['pick']+features['skip']==features['drink']
    return features,cards

def row(r,v,group,kind):
    flags,cards=detail(r,v)
    calls=v.get('calls',[])
    names=kind.split('+')
    used=sum(cards[n] for n in names)
    return dict(key=v['key'],room=r['room'] if 'room'in r else r['prefix']['room'],donor=r['donor'],group=group,
                kind=kind,arm=v['arm'],limit=v['limit'],build=v['build'],native=int(v['ok']),win=int(v.get('won',False)),
                death=int(v['ok'] and not v['won']),paid=v.get('paid',''),calls=len(calls),rolled=sum(c['d']['failed']>0 for c in calls),
                play=used,activated=int(used>0 or flags['drink']>0),**{k:flags[k] for k in 'drink second pick skip free copy petEnd tickets groups'.split()},
                steps=len(v.get('steps',[])),bound=int(v.get('bound',False)),error=v.get('error',''))
def readgroup(run,arm,kind):
    for f in sorted((OUT/run).glob('*-'+arm+'.gz')):
        v=get(f);r=get('newdom/'+v['key']+'.gz')
        assert r['phase']=='development'
        title='+'.join(n.split('.')[1]for n in r['issues'] if n.startswith(('card.','potion.')))
        yield row(r,v,kind,title)
def tally(rows,keys):
    out=[]
    for b in sorted({tuple(r[k]for k in keys)for r in rows}):
        sub=[r for r in rows if tuple(r[k]for k in keys)==b]
        z=dict(zip(keys,b));z['N']=len(sub);z['donors']=len(set(r['donor']for r in sub))
        z.update({k:sum(r[k]for r in sub)for k in 'bound native win death calls rolled steps activated play drink second pick skip free copy petEnd tickets groups'.split()})
        out.append(z)
    return out
def generate(token):
    data=[]
    for a in ('D0','D1'):
        for d,k in [('offers','single'),('belt1','paired'),('vis3','visitor')]:
            data.extend(readgroup(d,a,k))
        keys=[v['key'] for v in data if v['arm']==a]
        assert len(set(keys))==len(keys)
    assert sorted(r['key'] for r in data if r['arm']=='D0')==sorted(r['key'] for r in data if r['arm']=='D1')
    table(token+'-CARDS.csv',data)
    table(token+'-COUNTS.csv',tally(data,['group','kind','room','arm']))
    for r in tally(data,['group','room','arm']):
        print(*[r[k]for k in 'group room arm N native activated win rolled drink skip free copy'.split()])
    print('Failures after bind',[(r['key'],r['error'][:28])for r in data if r['bound'] and not r['native']])
if __name__=='__main__':generate(sys.argv[1])
