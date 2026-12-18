"""Deterministic restoration at the actual pre-Move boundary."""
from service1 import *
import entrance as ent
def request(t):
    x=ent.record(*t['loc']);assert x['id']==t['env'] and x['floor']==t['floor'] and x['room']==t['room']
    syn=t['source']!='natural'
    q=dict(ent.origin(x),seed=t['seed'],bare=False,battle=None,mode='codes' if syn else 'direct')
    if syn:q['codes']=t['codes']
    return q,x
def checkroot(t,z):
    q,x=request(t);assert 'failure' not in z,t
    a=z['fields'];h=a['trace'];r=h['before'];f=z['entry'];o=z['opening']
    assert a['enc'][:2]==[t['enc'],t['room']] and h['effective']==r and r['cursor']==h['cursor']
    assert a['act']==2 and r['floor']+1==t['floor']==a['floor'] and h['len']==len(f['deck'])
    assert r['hp']==t['hp'] and r['max']==t['max'] and r['gold']==t['gold'] and z['legal']
    assert sig(sorted(a['cards']))==t['h'] and sig(a['cards'])==t['ordered']
    assert h['first']+h['len']<=h['next']
    if t['source']=='natural':
        assert f==x['public'] and o==x['opening']
    else:
        assert t['where']<t['floor'] and f['instances']==[f'CardUid({i+1})' for i in range(h['len'])]
    return q
@lru_cache(maxsize=1)
def frozen_rules():return read(CD/'base.json')['rules']
def tags(name):
    if name in ('StrikeIronclad','DefendIronclad','AscendersBane'):return []
    result=[]
    for m,(sinks,users) in frozen_rules().items():
        if name in sinks:result.append(m+'/'+('setup' if name.endswith('Card') or name in ('DemonFormCard','Inflame') else 'trigger'))
        if name in users:result.append(m+'/'+('setup' if name.endswith('Card') or name in ('Bloodletting','Offering') else 'use'))
    if not result:result=['id/'+name]
    return sorted(set(result))
def pilot_data(phase):
    return load(read(Z/(phase+'-roster.json'))['list'])
def pair_label(t):return t['kind'] in ('pair_G','pair_E')
