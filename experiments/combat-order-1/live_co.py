"""CO1 adapter. W is the only value lane used by any hard-room treatment."""
from co import *
from order_co import census,local_features,wire,select,orient,token
from entry1 import ent,request,checkroot,tags
import rp_fight as rt,paired,arena,gc
nv=arena.nv
def local_eval(x,head):
    a,b,c=[np.asarray(t,dtype='f4') for t in head]
    return np.tanh(x[:,:40]@a.T+b)@c
def binary():return open_pin(read(Z/'build.json')['binary'])
def parameters(t):
    a,b,s=t
    return dict(arm=a,budget=b,seed=s)
def label(t):
    a,b,s=t
    return a+str(b)+(('-'+str(s)) if s else '')
def install(collect=False):
    lab=nv.LAB;lane=lab.lanes[W];m=lane.sc.model
    assert arena.tensor_id(m)==WEIGHT['hash']
    lab.co_model={};lab.co=None;lab.extract={}
    cache=[]
    def hidden(_,inputs,output):
        cache.append((inputs[0].detach().numpy(),output.detach().numpy().reshape(-1)))
    m.head[-1].register_forward_hook(hidden)
    original=lab.bridge.run
    underlying=lab.run
    def bridge(job,score,extra,clocks,*args,**kwargs):
        if not lab.co:return original(job,score,extra,clocks,*args,**kwargs)
        a,b,s=lab.co;actor,head=lab.co_model.get(s,(None,None))
        tuned=a in ('A','ALL')
        assert not tuned or actor is not None
        if a in ('L','RL','ALL'):assert head is not None
        new=dict(job,co=True,co_tag=s if tuned else 0,co_budget=b,co_head=actor if tuned else None,co_capture=lab.extract)
        decisions=[];lab.features=[]
        def score1(q):
            if q.get('act')!=2 or q.get('room') not in TIERS:return score(q)
            cache.clear()
            result,values=score(q)
            opts=q['c_menu'];n=len(opts)
            valid=[i for i,o in enumerate(opts) if not o['end'].get('terminal')]
            def features():
                assert cache and len(cache[0][0])==len(valid),(len(valid),[len(v[0]) for v in cache])
                hidden,output=cache[0]
                ends=[opts[j]['end'] for j in valid]
                assert np.max(abs(np.array([e['hp'] for e in ends])-output-np.array([values[i] for i in valid])))<.0001
                return local_features(ends,hidden)
            if collect:lab.features.append((valid,features() if valid else []))
            detail=None;final=result
            if not q['score_only'] or result>=n:
                def predict(indices,ends):
                    x=features()[[valid.index(j) for j in indices]]
                    return local_eval(x,head).tolist()
                final,detail=select(a,opts,values,result,q.get('co_pending',False),predict)
            decisions.append([result,final,detail])
            return final,values
        r=original(new,score1,extra,clocks,*args,**kwargs)
        logs=[l for l in r[0]['search_log'] if 'co' in l and ('chosen' in l or 'score_only' in l)]
        assert len(logs)==len(decisions),(len(logs),len(decisions))
        for l,memo in zip(logs,decisions):l['co']['local']=memo
        return r
    def run(*args,**kwargs):
        tick=arena.cpu()
        world,info=underlying(*args,**kwargs)
        lab.policy_ns=arena.cpu()-tick
        by={x['step']:x for x in world['search_log']}
        for r in info['b_receipts']:
            z=by[r['step']]
            if r['applied'] and 'co' in z:
                assert r['chosen']==z['co']['local'][0]-z['count']
                if r['chosen']!=z['chance_override']:
                    r['original_path']=r['path'];r['path']=z['options'][z['chance_override']]['actions']
        return world,info
    lab.bridge.run=bridge;lab.run=run
def historical():
    rt.Z=Z
    rt.binary=lambda n:binary() if n=='rep22_act2_1' else ent.binary(n)
    rt.setup();inside(rt.slot);install(True)
def natural(models):
    global signatures
    base=arena.engines()
    arena.engines=lambda:(binary(),base[1])
    setup({W:WEIGHT['ckpt']});install()
    signatures={}
    for s,ref in models.items():
        ck=load(ref);assert ck['seed']==int(s) and ck['W']==WEIGHT['hash']
        nv.LAB.co_model[int(s)]=(ck['actor'],ck['head'])
        signatures[int(s)]=ck['hash']
    assert not os.environ.get('CD2_SLOT')
def same_w(a,b):
    for k in ['tensor','proof','lanes']:assert a[k]==b[k],k
    x=a['world'];y=b['world']
    for k in ['tape','settled','ov_end','audit_root_public','status']:assert x[k]==y[k],k
    assert len(x['search_log'])==len(y['search_log'])
    for u,v in zip(x['search_log'],y['search_log']):
        assert nv.without_times({k:r for k,r in u.items() if k!='co'})==nv.without_times({k:r for k,r in v.items() if k!='co'}),u['step']
    assert nv.without_times(a['info']['b_receipts'])==nv.without_times(b['info']['b_receipts'])
def replay(t,extract,version=('W',96,0)):
    q,x=request(t);v=rt.pre.ask(q);assert sig(v)==t['root'];checkroot(t,v)
    rt.slot.write_bytes(packed(q))
    lab=nv.LAB;lab.co=version;lab.extract=extract
    a=arena.battle(rt.job_for(q,v),W)
    assert a['certified'] and not a['info']['invalid'] and a['tensor']==WEIGHT['hash']
    assert a['world']['audit_root_public']==dict(board=v['opening'],deck=v['entry']['deck'],menu=v['legal'],masked=v['mask'])
    return a
