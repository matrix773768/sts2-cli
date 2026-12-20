"""Out-of-process physical tape replay with an independent P2 and reference score pass."""
from bv import *
import public8 as pub
from collections import Counter
from multiprocessing.util import Finalize
sys.path.insert(0,str(H))
import bv8_ref
def start():
    global obs,planner,qualify,check,forms,summarize
    from audit_or import inspect as check,Observe,summarize_entry as summarize,boss_forms
    from od_models import qualify
    from OuterRoute.policy import P2
    forms=boss_forms()
    obs=Observe().__enter__()
    Finalize(None,obs.__exit__,args=(None,None,None),exitpriority=30)
    planner=P2()
def score(q,m,k):
    import numpy as np
    raw=np.asarray(m['raw'],dtype=np.float64)
    assert raw.shape==(3,4,5,3) and np.isfinite(raw).all()
    assert np.isfinite(np.asarray(m['future'])).all()
    p=pub.visible(q)
    assert pub.targets(p)==m['targets']
    y=p['pos'][1] if p['pos'] else 0
    t=min(1.,max(0.,(y-1)/(15-p['act'])))
    assert t==m['t']
    ids=[v['id'] for v in q['decision']['candidates']]
    assert ids==m['ids'] and len(set(ids))==4
    pred=raw[:,:,:,0].mean(0)
    rows={i:(x[0],sum(x[1:4])/3.,x[4]) for i,x in zip(ids,pred)}
    for arm in 'FPT':
        got,sc=bv8_ref.choose(rows,m['base'],ids[-1],t,arm)
        assert got==m['picks'][arm] and np.allclose(list(sc.values()),m['scores'][arm],rtol=0,atol=1e-10)
    assert (m['choice']==m['base'] if k=='L' else m['choice']==m['picks'][k])
def read_one(ref):
    s,k,path,h,size,*_=ref
    p=U/path
    assert p.stat().st_size==size and digest(p)==h
    a=load(p);w=a['world']
    start_cpu=time.process_time_ns()
    capped=a['status']=='ActionLimit'
    assert w['world']==s==a['seed'] and a['arm']==k
    if capped:
        obs.proc.stdin.write(orjson.dumps(dict(seed=s,tape=w['tape']))+b'\n')
        obs.proc.stdin.flush()
        x=orjson.loads(obs.proc.stdout.readline())
        assert w['status']=='Truncated' and w['steps']==2500==len(w['tape'])
        assert a['verified'] and a['verification']=='FULL' and a['proof']['actual'] and a['proof']['outside']
        assert x['fp']==w['hash'] and x['end']==w['ov_end'] and not x['death']
        assert 'post' not in x['fights'][-1] and len(x['fights'])==1+len(w['settled'])
        assert not a['proof']['boundary']['death']
        for g in 'bc':
            cnt=a['proof']['counts']
            assert cnt.get(g+'_submitted',0)==cnt.get(g+'_passed',0)
    else:
        check(a,s,k)
        x=obs.get(a)
    for f,y in zip(x['fights'],w['settled']):
        assert f['before'][0]==y['entry'] and f['post'][0]==y['hp'] and f['win']==y['win'] and f['enc']==y['enc']
    pending={x['step']:(x,z) for x,z in zip(a['query'],a['model_requests'],strict=True)}
    assert len(pending)==len(a['query'])
    count=Counter()
    planner.begin()
    bosses={}
    for r in w['rows']:
        t=r['step'];d=r['ov'];n=r['action'];typ=d['kind']
        assert w['tape'][t]==n and n!=r['mask']
        if typ not in ('route','rest','card'):
            assert n==d['base']
            continue
        v,m=pending.pop(t)
        q=pub.query(w,r,v)
        assert v['hash']==sig(q),(s,t,'input')
        assert n==m['choice'] and m['base']==d['base'] and m['step']==t
        assert m['kind']==typ
        opt,=[o for o in d['candidates'] if o['id']==n]
        assert opt['action']==q['legal'][n]
        if opt['projection']:assert all(r['ov_post'][key]==value for key,value in opt['projection'].items())
        if v['boss']:
            act=r['ov_pre']['act']
            assert bosses.setdefault(act,v['boss'])==v['boss']
        count[typ]+=1
        if typ!='card':
            assert planner.decide(q)==(n,m)
            continue
        assert m['reason']==qualify(q)
        count['card/'+m['reason']]+=1
        if m['reason']!='candidate':assert n==d['base']
        elif a['forced'] and a['forced'][0]==t:
            assert a['forced']==[t,n,sig(q)] and m['forced']
        elif a['model']:score(q,m,k)
        else:assert n==d['base']
    assert not pending
    entries=[]
    fb={f['boss']:f for f in w['settled'] if f['room']=='Boss'}
    for b in w['od_entries']:
        i=b['act']
        assert b['boss']==bosses[i]
        entry=summarize(w,b,fb,forms)
        entries.append(dict(act=i,up=sum(c['level']>0 for _,c in b['deck']),cards=len(b['deck']),relics=len(b['relics']),**entry))
    metrics={}
    for i in [1,2]:
        reached=[b for b in entries if b['act']==i]
        assert len(reached)<=1
        clear=int(bool(w['act2_milestones']['boss'+str(i)]))
        if reached:assert reached[0]['win']==clear
        assert clear<=len(reached)
        known=not capped or i<w['ov_end']['act']
        metrics['clear'+str(i)]=clear if known or clear else '?'
        metrics['reach'+str(i)]=len(reached) if known or reached else '?'
    assert int(a['status']=='Boss2Clear')==int(metrics['clear2']==1)
    return dict(seed=s,arm=k,path=path,hash=h,signature=a['signature'],status=a['status'],verification='FULL-prefix' if capped else 'FULL',
               metrics=metrics,entries=entries,rooms=x['rooms'],calls=dict(count),counts=a['proof']['counts'],
               battles=len(w['settled']),reader_cpu=time.process_time_ns()-start_cpu)
