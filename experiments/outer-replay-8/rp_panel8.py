"""Reconstruct the RP7 case/control join and lock all roles before collecting H."""
from rp_query8 import *
import csv,statistics
from rp_batch7 import SINGLETON
OUT=HERE/'results'
PACK=DES/'panels.json.gz'
OLD_OB=OLDOUT/'observations.json.gz'
def dbkey(t):
    return (t['id'],t['enemy'])
def summary7():
    with (OLDOUT/'choices.csv').open(encoding='utf-8-sig') as f:
        choices={(r['group'],r['id'],r['enemy']):r for r in csv.DictReader(f)
                 if r['arm']=='progress' and r['group'] in ('confirm','confirm2')}
    lock={dbkey(x['t']):x for x in fast(OLDOUT/'lock.json.gz')['rows'] if x['t']['group']=='confirm'}
    prob=fast(OLDOUT/'problems.json.gz')
    ob=fast(OLD_OB)
    first,second=[{dbkey(x['t']):x for x in ob[g]} for g in ['confirm','confirm2']]
    assert len(first)==131 and len(lock)==len(second)==132 and second.keys()==lock.keys()
    assert first.keys()<second.keys()
    cases=[]
    for key,item in first.items():
        name,e=key
        a,b=item,second[key]
        u=find(name)
        assert prob[name]=={k:v for k,v in u.items() if k !='public'}
        assert a['t']==lock[key]['t'] and b['t']==dict(a['t'],group='confirm2')
        assert a['t']['moves']==SINGLETON and a['t']['n']==16
        dead=[]
        skip=[]
        values=[]
        for g,v in [('confirm',a),('confirm2',b)]:
            c=choices[g,name,e]
            assert int(c['chosen'])==lock[key]['choice']['progress']
            d=all(r['won']==0 for r in v['rows'])
            assert int(c['all_dead'])==int(d)
            net=[statistics.mean(r['net'] for r in v['rows'] if r['a']==i) for i in range(4)]
            assert max(abs(x-y) for x,y in zip(net,orjson.loads(c['levels'])))<1e-6
            dead.append(d)
            values.append(net)
            skip.append(net[3]<min(net[:3]))
        cases.append(dict(id=name,enemy=e,seed=u['seed'],dead=dead,skip=skip,prior=lock[key]['choice'],
            n=values,history=u['menus'][0]['history'],offers=u['menus'][0]['offers']))
    assert len({t['seed'] for t in cases})==40 and len({t['id'] for t in cases})==66
    assert sum(all(t['dead']) and t['enemy'].endswith('BOSS') for t in cases)==36
    assert sum(all(t['skip']) for t in cases)==7
    return dict(cases=cases,missing=[list(k) for k in second.keys()-first.keys()])

def block(u,e,g,n,arms,tag=None,moves=None):
    return dict(id=u['id'],seed=u['seed'],enemy=e,g=g,n=n,arms=arms,
        moves=moves or actions(u),tag=tag or 'vital8/'+g+'/'+u['id'])

def panel():
    gate(800000000)
    plan=read(PLAN)
    reg=summary7()
    ob=fast(OLD_OB)
    units={}
    def add(t):
        units.setdefault(t['g'],[]).append(t)
    for r in reg['cases']:
        for g in ['targetA','targetB']:
            add(block(find(r['id']),r['enemy'],g,4,'H'))
    for s in plan['order']['pilot']:
        for u in library(s).values():
            if u['kind']=='one':
                for e in enemies(u,'r8-pilot'):
                    for g in ['pilotA','pilotB']:
                        add(block(u,e,g,4,'NH'))
    for name in ['base','strat','expand','more','dev']:
        for v in ob[name]:
            t=v['t']
            if t['hp']!='full' or not t['moves'][0]:
                continue
            u=find(t['id'])
            assert t['role']==u['role'] and u['seed'] in plan['old'][u['role']]
            train=name!='dev'
            assert t['moves']==actions(u)
            b=block(u,t['enemy'],'train' if train else 'dev',t['n'],'H' if train else '',
                    name+'/'+u['id'],t['moves'])
            add(dict(b,prior=t))
    for g in units:
        units[g].sort(key=lambda t:sig(['order8',t['id'],t['enemy'],t['tag']]))
    print({k:(len(v),sum(len(t['moves'])*t['n'] for t in v)) for k,v in units.items()})
    put5(PACK,dict(frozen=now().isoformat(),design=pin(PLAN),obs7=sha(OLD_OB),regression=reg,units=units))

if __name__=='__main__':
    panel()
