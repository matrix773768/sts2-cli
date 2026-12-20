"""Preflight, paired forecasts and progressive synthetic draft. Only the last step sees scoring."""
from sample import *
from registry import keys
import labels8
import numpy as np
from multiprocessing.util import Finalize
SERIES='v1'
def binaries():
    out={}
    for role in ('live2','proof1'):
        src=W/'native'/SERIES/role
        ref=load(src/'build.json')
        assert ref['parent']==sig(load(U/'assay'/role/'build.json')['code'])
        out.update(ref['bins'])
    for v in out.values():assert digest(A/v['path'])==v['sha256']
    return out
def boot():
    global reader,pipe
    import scoring
    reader=scoring.Reader('main')
    assert reader.identity==WEIGHT
    pipe=subprocess.Popen([A/binaries()['preflight']['path']],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    def close():
        pipe.stdin.close();pipe.stdout.close()
        assert pipe.wait(timeout=20)==0
    Finalize(None,close,exitpriority=15)
def preview(q,reject=False):
    pipe.stdin.write(orjson.dumps(q)+b'\n')
    pipe.stdin.flush()
    root=orjson.loads(pipe.stdout.readline())
    if reject:
        assert 'failure' in root
        return
    if 'failure' in root:raise ValueError(('native rejection',q['origin'],q.get('rp6',{}).get('donor')))
    assert root['fields']['enc'][0]==q['enc']
    return root
def condition(q,key):
    return dict(q,seed=key[0],key=key[1])
def actual_request(s,prefix,act,boss):
    return dict(bv8=True,origin=s,prefix=prefix,hp='full',enc=boss,act2_standard=act==2)
def boundary(b):
    return {k:x for k,x in b.items() if k not in ('outcome','step','edge','target')}
def validate(t,q,root):
    tr=root['fields']['trace']
    s=tr['source']
    assert sig(s)==t['source'] and q['enc']==t['boss']==tr['encounter']
    assert tr['entry_hp']==s['max' if q['hp']=='full' else 'hp']
    assert q['hp']=='actual' or not conflict(s)
    if 'edge' in q:
        assert sig(tr['boundary'])==t['boundary']
    else:
        assert sig(tr['draft'])==t['draft']
    assert pub.fingerprint(s)==t['build']
def target(q,source):
    return dict(q=q,source=sig(source),build=pub.fingerprint(source),boss=q['enc'])
def boss_task(r):
    begin=time.perf_counter()
    tasks={};pred={};evidence={}
    for arm in 'LP':
        v=r['arms'][arm]
        a=raw(v['rc']);w=a['world']
        b=next(x for x in w['od_entries'] if x['act']==2)
        j=b['step']
        assert sig(b)==v['fingerprint'] and v['prefix']==sig([r['world'],w['tape'][:j+1]])
        row=next(x for x in w['rows'] if x['step']==j)
        header=next(x for x in a['query'] if x['step']==j)
        query=pub.query(w,row,header)
        assert sig(query)==header['hash'] and pub.visible(query)['boss']==b['boss']==r['boss']
        t=pub.progress(row['ov_pre'],query['nodes'])
        assert t==1. and w['tape'][j]==b['edge'] and b['outcome']=='None'
        q=dict(actual_request(r['world'],w['tape'][:j],2,b['boss']),edge=b['edge'],hp='actual')
        # Unmodified replay witnesses the original pre-opening boundary and first frame.
        root=preview(condition(dict(q,original=True),r['keys'][0]))
        tr=root['fields']['trace']
        assert tr['boundary']==boundary(b)
        assert w['ov_fights'][-1]['entry']==root['entry'] and w['settled'][-1]['entry']==root['opening']['hp']
        p=tr['source']
        assert p['hp']==b['hp'] and p['boss']==b['boss'] and not conflict(p)
        for k in ['instances','deck','region','ascension','monster_visits','elite_visits']:
            assert p[k]==query['public'][k],k
        opp=pub.targets(p)
        seen=query['seen']
        states=[labels8.standardize(p),p]
        xs=[labels8.features(x,t,seen) for x in states]
        n,y,_=reader.estimate(xs,opp)
        evidence[arm]=dict(query=header['hash'],progress=t,history=seen,targets=opp,features=sig(xs),
            source=p,boundary=tr['boundary'],opening=root['opening']['hp'],original=sig(root))
        for name,val in [('N',n[:,0,-1]),('R',y[:,1,-1])]:
            tag=name+'_'+arm
            inp=dict(q,hp='full' if name=='N' else 'actual')
            tasks[tag]=dict(target(inp,p),boundary=sig(tr['boundary']))
            pred[tag]=dict(loss3=val[:,0].tolist(),win3=(1-val[:,1]).tolist(),
                           loss=float(val[:,0].mean()),win=float((1-val[:,1]).mean()))
    return dict(r=r,tasks=tasks,pred=pred,evidence=evidence,prep=time.perf_counter()-begin)
def first(r):
    a=raw(r['rc']);w=a['world'];x=r['start'];j=x['step']
    row=next(z for z in pub.candidates(a) if z['step']==j)
    hdr=next(z for z in a['query'] if z['step']==j)
    q=pub.query(w,row,hdr)
    assert sig(q)==x['query']==hdr['hash'] and x['L']==row['action']
    p=pub.visible(q)
    assert not conflict(p) and stage(p['act'],pub.progress(p,q['nodes']))==r['stage']
    m=reader.choose(q,'P')
    i=m['choice']
    other=rng('other',r['rc']['seed'],j).choice([n for n in range(4) if n!=i])
    return dict(r,A=i,B=other,L=x['L'],scores=m['scores']['P'],public=p,seen=q['seen'],
                prefix=w['tape'][:j],first_hash=sig(m))
def policy(p,t,seen,cards):
    # No donor identifiers, future items, horizon or combat/search seeds in this function.
    opts=[dict(p,deck=p['deck']+[v]) for v in cards]+[p]
    xs=[labels8.features(o,t,seen) for o in opts]
    n,_,_=reader.estimate(xs,pub.targets(p))
    values=[[r[0],sum(r[1:4])/3,r[4]] for r in n[...,0].mean(axis=0,dtype=np.float64)]
    pick,scores=pub.select(values,[0,1,2,3],3,0,t,'P')
    # A tie needs a fresh Legacy pass on this synthetic deck. Never import donor decisions.
    if scores.count(min(scores))>1:raise ValueError('synthetic exact minimum tie')
    return pick,scores,sig(xs)
def check_menu(x,checks):
    assert len(checks)==4 and all(c['adjacent'] for c in checks)
    assert checks[3]['stored'] is None and checks[3]['display'] is None
    for j,c in enumerate(checks[:3]):
        display=c['display']
        assert [display['kind'],bool(display['level'])]==x['cards'][j] and display['enchantments']==x['enchant'][j]
        assert c['historical_add']==[x['historical'][j]]
    return [z['stored'] for z in checks[:3]]
def choose_next(p,t,seen,cards):
    j,s,h=policy(p,t,seen,cards)
    return dict(pick=j,scores=s,input=h)
def path(r,src,menu,arm,key):
    p=r['public'];x=r['start'];first_id=r[arm]
    initial=actual_request(r['rc']['seed'],r['prefix'],x['act'],x['boss'])
    items=[dict(step=x['step'],act=x['act'],pick=first_id,gap=[])]
    q=dict(initial,rp6=dict(domain='bv8',adjacent=True,items=items,donor=src['rc']['seed']))
    def trace():
        return preview(condition(q,key))['fields']['trace']
    state=dict(p,deck=p['deck']+([x['historical'][first_id]] if first_id<3 else []))
    prev=0;last=x['t'];moves=[]
    for y in menu:
        assert y['act']==x['act'] and y['region']==x['region'] and y['t']>=last
        items.append(dict(step=y['step'],act=y['act'],pick=3,gap=src['tape'][prev:y['step']]))
        tr=trace()
        assert tr['source']['deck']==state['deck']
        cards=check_menu(y,tr['draft']['audit'][-1]['checks'])
        move=choose_next(state,y['t'],r['seen'],cards)
        j=items[-1]['pick']=move['pick']
        if j<3:state=dict(state,deck=state['deck']+[cards[j]])
        moves.append(dict(move,t=y['t'],cards=cards,drift=[j for j in range(3) if cards[j]!=y['historical'][j]]))
        prev=y['step'];last=y['t']
    tr=trace()
    audit=tr['draft']['audit']
    assert len(audit)==len(items) and check_menu(x,audit[0]['checks'])==x['historical']
    for row,i in zip(audit,items):
        assert row['step']==i['step'] and row['pick']==i['pick']
    for k,v in tr['source'].items():
        if k not in ('instances','boss'):assert state[k]==v,k
    assert tr['source']['instances'][:len(p['deck'])]==p['instances']
    return dict(target(q,tr['source']),draft=sig(tr['draft']),moves=moves,endpoint=tr['source'])
def growth_task(r):
    begin=time.perf_counter();pairs=[];switch=0
    for m,d in enumerate(r['suffix']):
        t=time.perf_counter()
        src=load(W/'public'/d['path'])
        assert src['rc']['seed']==d['seed']
        j=d['anchor']+1
        menu=src['menus'][j:j+d['h']]
        assert len(menu)==d['h'] and (r['horizon']=='fixed' or d['arrived'] and d['h']==d['count'])
        switch+=time.perf_counter()-t
        a,b=[path(r,src,menu,k,r['keys'][m][0]) for k in 'AB']
        pairs.append(dict(A=a,B=b,supply=sig([[x['cards'],x['enchant']] for x in menu]),
                          steps=[x['step'] for x in menu],edit=pub.edit(a['endpoint'],b['endpoint'])))
    return dict(r=r,pairs=pairs,switch=switch,prep=time.perf_counter()-begin)
