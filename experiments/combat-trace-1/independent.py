"""Verify the portable reader against the two FULL series and historical records.
This module does not call project.generate, decision.stages or the planner.
"""
from trbase import *
from replay_trace import target,semantics
import re,importlib.util
_spec=importlib.util.spec_from_file_location('trace1_portable',H/'reader.py')
reader=importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(reader)
from copy import deepcopy
def events(d,kind):return [v for v in d['events']if v['type']==kind]
def one(d,kind):
    r,=events(d,kind)
    return r
def fail_tests(ds):
    n=0
    for key,t,k,v in [('AP','step','code',500),('AP','step','parent',1),('AP','push','front',True),
       ('CP','admit','id',2),('BP','local','new',16),('CP','score','values',[0,64]),
       ('DP','prices','decision',0),('AP','finish','budget',0),('AP','play','code',0),('BP','stop','why','unknown_draw')]:
        d=deepcopy(ds[key])
        z=events(d,t)[0];assert z[k]!=v;z[k]=v
        try:reader.audit(d)
        except (AssertionError,KeyError,IndexError):n+=1
        else:raise RuntimeError((key,t,k))
    return n
def native(d,s,code):
    k,h,j=d['actions'][s['menu'][code]]
    opt=lambda n:'None'if n is None else f'Some({n})'
    if k=='end':return 'EndTurn'
    if k=='choice':return 'CombatResolveChoice { option: '+opt(h)+' }'
    if k=='card':return 'PlayCard { hand_idx: '+str(h)+', target: '+opt(j)+' }'
    if k=='drink':return 'DrinkPotion { potion_slot: '+str(h)+', target: '+opt(j)+' }'
    assert k=='discard'
    return 'DiscardPotion { potion_slot: '+str(h)+' }'
def verify_root(d,record,res,tries,steps,nodes,trace):
    w=record['world'];r=w['search_log'][0]
    assert r['step']==d['origin']['step'] and d['stats']==r['stats']
    a=w['settled'][0];assert len(w['settled'])==1
    assert all(a[k]==d['retrospective'][k] for k in ['hp','win','potions','enc'])
    assert len(a['actions'])==d['retrospective']['fightActions']
    assert a['actions'][r['step']:r['step']+len(res['played'])]==[
        [j+r['step'],code,native(d,d['states'][nodes[next(t for t in nodes if (steps[t]['path']if t else [])==res['played'][:j])]],code)]
        for j,code in enumerate(res['played'])]
    assert res['played']==w['tape'][r['step']:r['step']+len(res['played'])]
    assert one(d,'commit')['actor']==r['actor']
    assert r.get('chosen',r.get('chance_override'))==res['selected']
    assert len(res['ids'])==r['count']
    values=r.get('scores',[])
    if values:
        assert one(d,'score')['values']==values
        for n,v in enumerate(r['options']):
            t=res['ids'][n]
            assert steps[t]['path']==v['actions']
            end=v['end']
            if not end.get('terminal'):
                z=d['states'][nodes[t]]
                assert [z[k] for k in ('hp','block','energy','powers')]==[end[k]for k in ('hp','block','energy','powers')]
                assert z['enemy']['hp']==end['enemies'][0]['hp']
                assert [d['cards'][c]['id'] for c in z['discarded']]==[c['kind'] for c in end['discard']]
            else:assert end['hp']==values[n]
    if 'co'in r:
        local=one(d,'local');assert r['co']['local']==[local['old'],local['new'],local['head']]
    cond=[x for g in (record['result']['b_receipts'],record['result']['c_receipts'],w['por']['additional']) for x in g if x['step']==r['step']]
    assert len(cond)==len(events(d,'prices'))
    for x in cond:
        price=one(d,'prices');assert x['chosen']==price['decision']
        if 'values'in x:
            assert x['actions']==price['codes'] and x['values']==price['values']
            rows=[s for a in x['samples']for s in a]
        else:
            rows=x['samples']
            assert price['values']==([x['quote']] if 'quote' in x else [x['estimates'][v['id']]for v in x['candidates']])
        assert [s['quote']for s in rows]==[v for g in price['samples']for v in g]
        assert [[a[1]for a in s['actions']]for s in rows]==[v['path']for g in one(d,'conditions')['rows'] for v in g]
        assert all(s['verified'] for s in rows)
    if not trace:return
    raws=r['trace1'];frames=[e for e in raws if e['type']=='step'];assert len(frames)==len(steps)
    known={};visits=0
    for y in raws:
        if y['type'] in ('init','step','after'):
            for u in y['frame']['instances'][:len(y['frame']['board']['hand'])]:known.setdefault(u,len(known)+1)
    for i,x in enumerate(frames,1):
        v=steps[i];s=d['states'][v['pre']];f=x['frame'];b=f['board']
        assert (i,v['n'],v['path'])==(x['i'],x['n'],x['path'])
        assert s['mask']==f['mask'] and [native(d,s,j)for j in range(len(s['menu']))]==f['menu']
        assert s['instances']==[known[u]for u in f['instances'][:len(b['hand'])]]
        for t,c in enumerate(b['hand']):
            c2=d['cards'][s['hand'][t]]
            assert (c2['id'],c2['cost'],c2['level'])==(c['kind'],c['cost'],c['level'])
        assert s['hp']==b['hp'] and s['enemy']['hp']==b['enemies'][0]['hp'] and len(b['enemies'])==1
        assert s['powers']==b['powers'] and s['potions']==b['potions'] and s['block']==b['block'] and s['energy']==b['energy']
        if b['choice']:assert s['choice']==b['choice']
        visits+=len(f['menu'])
    return visits
def compute():
    guard()
    data=reader.read(PUBLIC)
    assert re.findall(rb'"key":"(.*?)"',raw(data)) == [k.encode()for k in sorted(RUNS)] and raw(data).count(b'"key"')==len(RUNS)
    assert not re.search(rb'(?i)([a-z]:[\\/]|"seed"|"keys"|"bag"|"draw"|"top"|"bottom"|"uid"|"prefix"|CardUid\(|CreatureUid\()',raw(data))
    ds=data['runs'];cases=read(base.X/'case-data.json')
    meta=read(T/'build/r1/meta.json')
    assert pinned(meta['binary']) and fh(ENGINE/'por.exe')==PIN
    rows={};logs={}
    for k in RUNS:
        d=ds[k];res,ts,steps,nodes=reader.audit(d);obs=read(T/('runs/obs1/'+k+'.gz'))
        plain=read(T/('runs/base1/'+k+'.gz'))
        b,c,old,public,ref=target(k)
        rows[k]=r=dict(ledger=res,official=old is not None,config=sig(c),frozenRef=ref,public=sig(public),
            endpointValues=obs['world']['search_log'][0].get('scores',[]),retrospective=d['retrospective'])
        r['archive']='paired + matrix' if k=='AP' else 'POR3 cold + panel' if k!='ARef' else 'same public root only'
        rawTrace=obs['world']['search_log'][0]['trace1']
        assert 'trace1' not in plain['world']['search_log'][0]
        assert next(e['frame']for e in rawTrace if e['type']=='init')['board']==public['board']
        r['flows']=semantics(plain)
        for fresh,tag,trace in [(obs,'obs1',True),(plain,'base1',False)]:
            run=T/'runs'/tag;seal=read(run/'done.json')['rows'][k]
            assert seal['proof']==fh(run/(k+'.gz')) and seal['config']==sig(c) and seal['public']==sig(public)
            assert seal['binary']==(PIN if not trace else meta['binary']['sha256'])
            assert fresh['verified'] and fresh['verification']=='FULL' and fresh['proof']['actual']
            p=fresh['proof'];assert p['extra']['submitted']==p['extra']['passed'] and not p['extra']['rejected']
            for name in ['b','c']:assert p['counts'].get(name+'_submitted',0)==p['counts'].get(name+'_passed',0)
            assert r['flows']==semantics(fresh)==seal['semantic']
            tests=verify_root(d,fresh,res,ts,steps,nodes,trace)
            if trace:r['menuItems']=tests
        if old:
            assert semantics(old)==r['flows'];verify_root(d,old,res,ts,steps,nodes,False)
        if k[0]!='A':
            pos=d['origin']
            entry,=[a for a in cases if a['tag']==pos['panel']and a['i']==pos['i']and a['j']==pos['j']]
            arm=entry['arms'][k[1:]];v=arm['at']
            assert v['actions']==res['played'] and v['stats']==d['stats']
            assert [x['score']for x in v['candidate']]==r['endpointValues']
            assert [x['actions'] for x in v['candidate']]==[steps[t]['path'] for t in res['ids']]
            assert v['real']==[x[2]for x in obs['world']['settled'][0]['actions'][pos['step']:pos['step']+len(v['actions'])]]
            assert all(arm[x]==d['retrospective'][x]for x in ('win','hp','potions'))
        r['sameDose']=dict(discreteDifferences=0,maxAbsScoreDiff=0,full=2)
        r['charged']=dict(C=one(d,'score')['forwards'] if events(d,'score')else 0,
          conditionForwards=sum(x['forwards']for x in events(d,'prices')),otherSamples=res['rows'],executed=len(res['played']),
          restored=sum(len(t['path'])-t['end']+t['start']-1 for t in ts))
        logs[k]=steps
        print(k,res['steps'],r['menuItems'],r['charged'],flush=True)
    widths=[]
    for p,b in [('AP','ARef'),('BW48','BP'),('CW48','CP')]:
        n=len(logs[p])
        for i in range(1,n+1):
            x=logs[p][i];y=logs[b][i];assert x['path']==y['path']
            assert ds[p]['states'][x['pre']]==ds[b]['states'][y['pre']]
        x,y=rows[p],rows[b];q=x['endpointValues'];r=y['endpointValues']
        assert y['ledger']['ids'][:len(q)]==x['ledger']['ids']
        widths.append(dict(small=p,large=b,common=n,largeFirstExtra=n+1,deltas=[[j,v,r[j],v-r[j]]for j,v in enumerate(q)if v!=r[j]]))
    return dict(records=rows,negative=fail_tests(ds),widths=widths,
        summary={t:sum(r['ledger'][t]for r in rows.values()) for t in ['steps','attempts','rows','queue','denied']})
if __name__=='__main__':
    v=compute();print(v['summary'],v['widths'],v['negative'])
    if not (T/'closed.json').exists():put(T/'comparison.json',json.loads(json.dumps(v)))
    else:assert read(T/'comparison.json')==json.loads(json.dumps(v))
