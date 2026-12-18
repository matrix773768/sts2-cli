"""Engineering gates on fresh sealed pilot domains only."""
from arena import *
from copy import deepcopy
def probes(a):
    lab=nv.LAB
    tests=[]
    menu=next(m['options'] for m in a['world']['search_log'] if m.get('scores') and
                 any(not o['end'].get('terminal') for o in m['options']))
    query=dict(c_menu=menu,deck=a['world']['audit_root_public']['deck'])
    for n in paired.ARMS[1:]:
        paired.select(n)
        for act,g,h in [(1,'Elite',True),(1,'Boss',True),(1,'Monster',False),(2,'Monster',False),
                        (2,'Special',False),(2,'Unknown',False),(2,'Elite',True),(2,'Boss',True)]:
            lane=lab.score_lane(dict(room=g,act=act),'B2-NBC',h)
            key=n if act==2 and h else 'B40' if h else 'JB'
            assert lane is lab.lanes[key]
        lane.clock=Counter()
        hidden=deepcopy(query);hidden.update(seed=123,key=-67)
        for q in hidden['c_menu']:
            q['end'].update(seed=0,future_draw=[4,5,6],actual_key=777)
            for e in q['end']['enemies']:e['future_intent']='private'
        assert lane.score(hidden)==lane.score(query)
        try:lane.score(dict(deck=query['deck'],c_menu=[{}]))
        except ValueError:pass
        else:raise AssertionError('accepted invalid endpoint')
        tests.append(n)
    return tests
def close_scores(a,b,item,details):
    w1,w2=[x['world'] for x in [a,b]]
    calls=[];changes=[];near=0
    quotes=[{x['step']:x for x in ans['info']['b_receipts']} for ans in (a,b)]
    for x,y in zip(w1['search_log'],w2['search_log']):
        t=x['step']
        if w1['tape'][:t]!=w2['tape'][:t]:break
        assert t==y['step'] and x['options']==y['options']
        if not x.get('scores'):continue
        s,r=map(lambda q:np.asarray(q['scores'],float),(x,y))
        calls.extend(s-r)
        key='chosen' if 'chosen' in x else 'score_only'
        if len(s)>=2:near+=int(np.diff(np.sort(s)[-2:])[0]<=.0002)
        if x[key]!=y[key]:
            gap=abs(s[x[key]]-s[y[key]])
            changes.append([t,key,x[key],y[key],gap])
            assert gap<=.0002,changes
        if t in quotes[0] and t in quotes[1]:
            u,v=(q[t] for q in quotes)
            if None not in (u['quote'],v['quote']):
                calls.append(u['quote']-v['quote'])
                near+=int(abs(s[u['chosen']]-u['quote']-1)<=.0002)
                if u['applied']!=v['applied']:
                    gap=abs(s[u['chosen']]-u['quote']-1)
                    changes.append([t,'threshold',u['applied'],v['applied'],gap])
                    assert gap<=.0002
        if changes:break
    assert changes or w1['tape']==w2['tape']
    details.append(dict(key=unique(item),flips=changes,near=near,n=len(calls)))
    return calls
def main():
    path,=(R/'pilot').glob('native*/full.json')
    d=read(path);refs=read(open_pin(d['plan']))['models']
    setup(refs)
    tests=[];details=[];diff=[];calls=Counter();sizes=[]
    for ref in d['raw']:
        rec=obj(open_pin(ref));a=rec['answers'];sizes.append(ref['bytes'])
        for name in refs:
            if name.endswith('0'):equivalent(a[name],a[name[:-1]+'1'])
            for k,c in a[name]['lanes'].items():calls[name+'-'+k.split('/')[-1]]+=c
        if not tests and a['P0']['lanes']:tests=probes(a['P0'])
        equivalent(a['P0'],a['W400'])
        diff.extend(close_scores(a['P0'],a['W1600'],rec['item'],details))
    assert tests and all(v>0 for v in calls.values()) and len(calls)==24
    err=[max(map(abs,diff)),np.mean(np.square(diff))**.5]
    assert err[0]<=.001 and err[1]<=.0001
    print(put(R/'pilot/gate.json',dict(pilot=pin(path),calls=calls,interference_tests=tests,native=err,details=details,
                 sizes=sizes,checked=stamp())),err,sum(x['near'] for x in details),sum(len(x['flips']) for x in details),flush=True)
if __name__=='__main__':
    try:main()
    finally:
        import multiprocessing.util
        multiprocessing.util._run_finalizers(20)
