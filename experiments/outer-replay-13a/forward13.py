"""Frozen CPU inference only. The network sees one post-claim public state and one opponent."""
from base13 import *
sys.path.insert(0,str(E12))
import domain12 as lab
import rp_predict12 as old
from rp_pool12 import allocate,identity
from risk7 import resource
from risk12 import torch
from functools import lru_cache
import gc

@lru_cache(None)
def network(name,seed):
    if name in ('V7','resource'):
        file=res(9)/f'weights-{seed}.npz'
        assert sha(file)==read(res(9)/'manifest.json')[file.name]
        net=old.load_bundle(file,old.MODELS9)[name]
        assert net.scalar==(name=='resource')
    else:
        net=old.read_best(old.weights(seed,name))
    return net.eval()
def separation():
    assert lab.sealed() and lab.sha(lab.POLICY)==POL
    cfg=allocate()
    config=read(job(12)/'design/partition.json')
    assert config==dict(cfg,time=config['time'])
    assert old.CFG['pretrained']==sha(res(9)/'manifest.json')
    assert old.RUNS==tuple(INITS)
    meta=read(job(12)/'model/information.json.gz')
    used=set(int(x.split('_')[0]) for seq in [*meta['arms'].values(),meta['dev']] for x in seq)
    used.update(config['order']['pilot']+config['order']['train'][-128:])
    sets={'training_and_dev':used}
    for n in [10,11]:
        z=read(verified(n,'held.json.gz'))
        sets[str(n)]={v['seed'] for v in z['lock']['prediction']['allocation']}
    z=read(job(12)/'design/unscored.json.gz')
    for k in ('held','transfer'):sets[k]={r['seed'] for r in z[k]}
    for field in ['seed','low32','master','canon']:
        a=[{identity(s)[field] for s in ss} for ss in sets.values()]
        for x,y in combinations(a,2):assert not x&y
    return dict(groups={k:len(ss) for k,ss in sets.items()},excluded_history=cfg['known'],encoder=cfg['encoder'],
                code=sha(E12/'risk12.py'),split=sha(job(12)/'design/partition.json'),policy=POL,atlas=lab.sig(old.catalog()[0]),
                models={a:[old.fingerprint9(network(a,k)) for k in INITS] for a in ARMS[:-1]})
def score(items,span):
    pack=old.batch(items,'cpu')
    out=[]
    for arm in ARMS[:-1]:
        out.append(np.stack([old.pred(network(arm,seed),pack) for seed in INITS],1))
    out.append(np.repeat(np.array([[s['cap']] for s,e in items],float),3,1))
    p=np.stack(out,1)
    # Mathematically identical resource queries can differ by a few FP32 ulps across batches.
    # Give each such group one common value. Original five models remain byte aligned.
    groups=defaultdict(list)
    for i,(s,e) in enumerate(items):groups[(e,*resource(s))].append(i)
    maxspread=0.
    for ix in groups.values():
        a=p[ix,-2]
        maxspread=max(maxspread,float(np.ptp(a,axis=0).max()))
        p[ix,-2]=a.mean(0)
    assert maxspread<0.001 and np.isfinite(p).all()
    return p.reshape(-1,2,span,len(ARMS),3).transpose(0,1,3,4,2),maxspread
def card_code(card):
    return 'SKIP' if card is None else sig(card)
def metrics(u,states,opponents):
    start=u['start']
    assert len(u['native'])==len(states) and all(u['native'])
    p0=states[-1]
    assert p0['cap']==p0['hp']==start['max'] and p0['act']==u['act']
    assert len(p0['deck'])==len(start['deck'])
    assert len(opponents)==2 and opponents[0].endswith('_ELITE') and opponents[1].endswith('_BOSS')
    base=[card_code(x) for x in p0['deck']]
    additions=[];names=[]
    for menu in u['menus']:
        row=[v['stored'] for v in menu['options']]
        assert row[3] is None and len(row)==4
        additions.append([card_code(v) for v in row])
        names.append([v['kind'] if v else 'SKIP' for v in row])
    for st,path in zip(states,product(range(4),repeat=len(names)),strict=True):
        assert {k:v for k,v in st.items() if k!='deck'}=={k:v for k,v in p0.items() if k!='deck'}
        expected=base+[additions[j][a] for j,a in enumerate(path) if a!=3]
        assert sorted(expected)==sorted(card_code(c) for c in st['deck'])
    hist=[q['history'] for q in u['menus']]
    return dict(seed=u['seed'],id=u['id'],enemies=opponents,act=u['act'],region=u['region'],
        floor=u['menus'][0]['floor'],size=len(base),cap=p0['cap'],history=index(hist),offers=names,permanent=additions,
        resource=resource(states[index(hist)]),resource_hash=sig(resource(states[index(hist)])),
        post_names=[x['kind'] for x in states[index(hist)]['deck']],endpoints=[lab.sig(t) for t in states],
        ancestors=lab.sig(u),native=lab.sig(u['native']))
def sing(pr):
    qs=read(verified(12,'questions.json.gz'))['items']
    panel=load(verified(12,'panel.npz'))
    inputs=[];rows=[]
    for q,p in zip(qs,pr['main']['rows'],strict=True):
        u=old.find(q['key'])
        assert lab.sig(u)==p['question']['digest'] and len(u['menus'])==1
        states=old.views(u,False)
        assert states==old.views(u,True)
        meta=metrics(u,states,q['enemies'])
        assert all(q[k]==meta[k] for k in ['act','floor','region','seed','size','history'])
        rows.append(dict(meta,slot=q['slot']))
        inputs.extend((x,e) for e in q['enemies'] for x in states)
    assert lab.sig([lab.sig(x) for x in inputs])==pr['main']['input']
    p,eps=score(inputs,4)
    for j,m in enumerate(panel['models']):
        np.testing.assert_array_equal(p[:,:,ARMS.index(m)].transpose(0,2,1,3),panel['predicted'][:,j])
    return rows,p,dict(resource_eps=eps,locked_error=0.,questions=len(rows))
def trees(n,pr):
    refs={}
    if n==12:
        allocation=[r['question'] for r in pr['transfer']['rows']]
        for r in pr['transfer']['rows']:
            q=r['question']
            for m in ('V7','Mix-Card'):
                refs[q['id'],q['enemy'],m]=np.array(r['hp'][m])
        fetch=old.find
    else:
        z=read(verified(n,'held.json.gz'))
        pred=z['lock']['prediction']
        allocation=pred['allocation']
        for r in pred['results']:
            if r['arm']=='V7' and r['id'].endswith('d3'):
                key=r['id'],r['enemy'],'V7'
                refs.setdefault(key,np.full((3,84),np.nan))[INITS.index(int(r['run']))]=r['values'][:84]
        fetch=z['roots']['db'].__getitem__
    inputs=[];meta=[]
    for i in range(0,len(allocation),2):
        q,t=allocation[i:i+2]
        u=fetch(q['id'])
        assert u['id']==t['id'] and u['seed']==q['seed']==t['seed'] and u['act']==t['act']==q['act']
        if n==12:assert lab.sig(u)==q['digest']==t['digest']
        opponents=[q['enemy'],t['enemy']]
        for enemy in opponents:
            for d in (1,2,3):
                v=fetch(u['id'][:-1]+str(d))
                assert v['start']==u['start'] and v['menus']==u['menus'][:d]
                states=old.views(v,False)
                assert states==old.views(v,True)
                inputs.extend((s,enemy) for s in states)
        meta.append(metrics(u,states,opponents))
    if n==12:assert lab.sig([lab.sig(x) for x in inputs])==pr['transfer']['input']
    p,eps=score(inputs,84)
    err=0.
    frozen=read(verified(12,'transfer_choices.json.gz'))['items']
    for j,m in enumerate(meta):
        for k,enemy in enumerate(m['enemies']):
            for a in (['V7','Mix-Card'] if n==12 else ['V7']):
                locked=refs[m['id'],enemy,a]
                v=p[j,k,ARMS.index(a)]
                e=float(np.abs(locked-v).max())
                err=max(err,e)
                assert e<=(0. if n==12 else .001),(n,a,e)
                if n==12:
                    record,=[x for x in frozen if x['seed']==m['seed'] and x['enemy']==enemy]
                    assert record['history']==m['history']
                    for mode,values in choose(v).items():
                        assert values.tolist()==record[a+'_'+mode]
    return meta,p,dict(resource_eps=eps,locked_error=err,questions=len(meta))
def main():
    old.configure('cpu')
    torch.set_grad_enabled(False)
    for n in (10,11,12):manifest(n)
    pr=read(job(12)/'model/predictions.json.gz')
    info=separation()
    assert pr['replacement'] and pr['policy']==POL
    for arm,h in pr['main']['weights'].items():assert info['models'][arm]==h
    for n in (0,12,11,10):
        rows,p,check=sing(pr) if n==0 else trees(n,pr)
        info[str(n)]=check
        print('verified forward',n,p.shape,check,flush=True)
        array('scores'+str(n)+'.npz',models=ARMS,prediction=p)
        emit('inputs'+str(n)+'.json.gz',rows)
        gc.collect()
    info['process_cpu']=round(time.process_time(),3)
    emit('forward.json',info,WORK)
    info.pop('process_cpu')
    emit('scoring.json',info)
if __name__=='__main__':main()
