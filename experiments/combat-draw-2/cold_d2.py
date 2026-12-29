"""Replay before reading outcome summaries. Independent of the scheduler and its scores."""
from freeze_d2 import *
from collections import Counter
import copy
import math
cold=hp.verify12.cold
reject=hp.verify12.reject
def ledger(x,counts):
    z=x['result']
    if z['arm']=='P':cold.settlement(z)
    else:counts.update(hp.verify12.validate(x))
    assert z['settled']>=0 and z['won']==(z['settled']>0)
    assert len(z['tape'])==len(z['fees'])
    assert z['paid']==sum(z['fees']) and z['drink']>=0
def verify_groups():
    dev=nine.old.get('registry.json')['worlds']
    sets={}
    for prefix,data in [('one',read(D1/'sample.json')),('two',get('sample.json'))]:
        for group,rows in data['roles'].items():
            key=prefix+group;ids=sets[key]=set()
            for p in rows:
                w=dev['dev'][p['i']]
                keys=register8.ids.four(w)
                assert len(keys)==4 and not (keys&ids)
                ids.update(keys)
                if prefix=='two':assert p['donor']==sha(raw(w))[:16]
            if prefix=='two':assert all(v==(4 if group=='pilot'else 8)for v in Counter(p['cell']for p in rows).values())
    for name,entries in dev.items():
        if name!='dev':
            assert all(not (register8.ids.four(w)&(sets['twopilot']|sets['twoconfirm']))for w in entries)
    for name,ids in sets.items():
        if name.startswith('two'):assert all(not (ids&v)for k,v in sets.items()if k!=name)
    return {k:len(v)for k,v in sets.items()}
def replay():
    pin=lock();groups=verify_groups()
    results=[];counts=Counter();saved={};refs={};bad=[]
    with closing(api.pv.g.Probe('g3'))as probe:
        for i,r in enumerate(panel('confirm')):
            root=api.pv.from_p2(probe,'dev',(r['i'],r['j']))
            q=req(r);assert api.hdr(root['prefix'])==q
            path=f"series/{r['id']}.gz"
            data=get(path);saved[path]=digest(OUT/path)
            assert data['lock']==pin and data['id']==r['id'] and data['entry']==root['prefix']['entry']
            assert sorted(data['order'])==sorted(data['runs'])==['P','b','fixed','test']
            base=get('base/'+r['id']+'.gz')
            old=data['runs']['b']
            assert old['status']==base['status']
            arm=base.get('result',{}).get('arm','gap')
            if arm!='gap':
                assert old['result']['tape']==base['result']['tape']and old['result']['settled']==base['result']['settled']
            for method,x in data['runs'].items():
                u=x.get('result')
                if x['status']=='complete':
                    ledger(x,counts)
                    assert cold.physical_replay(probe,q,u)==root['frame']
                    assert method=='P'or arm=='gap'or arm==u['arm']
                    if method=='test'and u['arm']=='H'and any(y['s']and y['s']['columns']for y in u['rows']):refs['H']=x
                    if method=='test'and u['arm']=='M':refs['M']=x
                    counts['actions']+=len(u['tape']);counts['FULL']+=1
                    if method in ('fixed','test') and arm=='M':assert u['tape']==old['result']['tape']
                    if method=='test'and arm=='H':
                        assert all(z['s']['fuel']>=0 for z in u['rows']if z['s'])
                else:bad.append([r['id'],method,x.get('failed')])
                results.append(dict(id=r['id'],donor=r['donor'],cell=r['cell'],enc=data['enc'],arm=arm,entry=data['entry'],name=method,
                    order=data['order'].index(method),status='FULL'if u else x.get('failed','gap'),ns=x['ns'],
                    won=int(u['won'])if u else'',hp=u['settled']if u else'',paid=u['paid']if u else'',drink=u['drink']if u else'',discard=u['discard']if u else'',
                    acts=len(u['tape'])if u else'',tape=sha(raw(u['tape']))if u else'',proof=saved[path]))
            if i%16==15:info(i+1,counts['FULL'],counts['actions'])
    assert len(results)==256
    def poison(which):
        x=copy.deepcopy(refs['M'if which in ('charge','law','quote')else'H'])
        u=x['result']
        if which=='score':u['settled']+=1
        if which=='payment':u['fees'][0]+=1
        if which=='commit':u['rows'][0]['a']+=1
        if which=='risk':next(r['s']for r in u['rows']if r['s']and r['s']['columns'])['columns'][0][3]=512
        if which=='charge':u['math']['paid'][0]+=1
        if which=='law':u['math']['law'][0]=[2,1]
        if which=='quote':u['math']['quotes'][0]['quote']+=1
        ledger(x,Counter())
    neg={k:reject(lambda:poison(k))for k in ('score','payment','commit','risk','charge','law','quote')}
    export('FULL.csv',results)
    info(groups,counts,neg,bad,save('cold.json',dict(lock=pin,groups=groups,runs=saved,counters=counts,failures=bad,negatives=neg,csv=digest(DOC/'FULL.csv'))))
if __name__=='__main__':replay()
