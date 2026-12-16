"""Only sealed seed-level checkpoints can commit decisions. Never fetch held battle outcomes."""
from rp_train9 import *

def normalize(v):
    a,b=min(v),max(v)
    return [(x-a)/(b-a) if b>a else 0. for x in v]

def merge(a,b,normalized=False):
    if normalized:a,b=normalize(a),normalize(b)
    return [(x+y)/2 for x,y in zip(a,b,strict=True)]

def joint_decisions(rows):
    pairs=defaultdict(dict)
    for r in rows:pairs[r['id']][r['enemy'].split('_')[-1]]=r
    out=[]
    for k,entries in pairs.items():
        e,q=entries['ELITE']['p'],entries['BOSS']['p']
        for a in MODELS9:
            out.append(dict(id=k,arm=a,A=decide(merge(e[a],q[a])),B=decide(merge(e[a],q[a],True))))
    return out

def check_fit(fit,stream,seeds):
    r=RULES
    assert fit['seed'] in seeds and fit['rules']==r
    assert fit['stream']==stream['digest'] and min(stream['uses'])>0
    assert sum(stream['uses'])==r['steps']*r['groups']
    assert len(fit['curve'])==len(MODELS9)*r['steps']//r['check']
    assert len({v['common'] for v in fit['init'].values()})==1
    for a in MODELS9:
        v=[x for x in fit['curve'] if x['arm']==a]
        assert [x['step'] for x in v]==list(range(r['check'],r['steps']+1,r['check']))
        selected=min(v,key=lambda x:x['selected_hp'])
        assert all(selected[k]==y for k,y in fit['best'][a].items() if k!='hash')
        assert len(selected['decisions'])==134
        assert all(np.isfinite(x['grad']) and np.isfinite(x['encoder_grad']) for x in v)
        for row in v:
            assert abs(sum(row[k] for k in FIELDS)-row['loss'])<1.e-6
            if a in M_ARMS:assert row['n_moment']==row['h_moment']==row['n_death']==row['n_progress']==0.
            if a not in PAIR_ARMS:assert row['h_pair']==0.
        for step in (128,1024,2048):
            q=[x for x in fit['shares'] if x['arm']==a and x['step']==step and x['enemy']!='all']
            assert sum(x['n'] for x in q)==r['batch']*r['check']
            assert abs(sum(x['share'] for x in q)-1)<1.e-6

def replay(fit,weights,panel,atlas,s0,dev,dev_rows):
    nets=load_bundle(weights,MODELS9)
    precision={}
    for a,n in nets.items():
        old=fit['best'][a]
        assert fingerprint9(n)==old['hash']
        v=dev_metrics(a,n,dev,dev_rows,s0)
        changed=[j for j,(u,w) in enumerate(zip(v['decisions'],old['decisions'],strict=True)) if u!=w]
        precision[a]=dict(cpu=v['selected_hp'],training=old['selected_hp'],different=changed)
    task=panel['units']['primary']
    rows=predict(MODELS9,nets,panel['db'],task,atlas,s0)
    for t,r in zip(task,rows,strict=True):
        assert panel['db'][t['id']]['seed']==t['seed']
        assert len(r['p'])==len(MODELS9) and all(len(v)==4 for v in r['p'].values())
    return dict(seed=fit['seed'],models=fit['model'],precision=precision,rows=rows,joint=joint_decisions(rows))

def lock():
    gate(750000000)
    assert not (JOB/'samples').exists() and not LOCK.exists()
    device=configure();gc.disable()
    panel=fast(TEST)
    plan=read(PLAN)
    g=fast(GROUPS)
    assert plan['rules']==RULES and panel['units']==make_tasks(panel['db'],plan['order']['held'])
    db,d,idx,part,_=source()
    assert not set(g['branches'])&set(panel['db'])
    assert len(fast(DES/'keys.json.gz')['keys'])==sum(len(v)*RULES['keys'] for v in panel['units'].values())
    dev_rows=d['data']['dev']
    atlas=d['meta']['atlas']
    dev={h:build_data(db,dev_rows,atlas,h,False) for h in set(['cpu',device])}
    refs=[];pred=[]
    for i,seed in enumerate(RULES['seeds']):
        fit=fast(fit_file(seed))
        assert fit['groups']==pin(GROUPS)
        check_fit(fit,g['streams'][i],RULES['seeds'])
        refs.append(pin(fit_file(seed)))
        weights=open_pin(fit['model'])
        assert fit['device']==device
        nets=load_bundle(weights,MODELS9,device)
        for a,n in nets.items():
            v=dev_metrics(a,n,dev[device],dev_rows,g['scale'])
            assert all(v[k]==fit['best'][a][k] for k in v),(seed,a)
        pred.append(replay(fit,weights,panel,atlas,g['scale'],dev['cpu'],dev_rows))
        print(seed,'GPU selected checkpoints reproduced; dev CPU changes',
              {a:len(x['different']) for a,x in pred[-1]['precision'].items()},flush=True)
    # CPU predictions are authoritative including all numerical ties.
    stamp=dict(time=now().isoformat(),blind=pin(TEST),keys=pin(DES/'keys.json.gz'),plan=pin(PLAN),
       extra=pin(DES/'extra-keys.json'),groups=pin(GROUPS),fits=refs,predictions=pred,
       inputs={k:sig(v) for k,v in panel['db'].items()},
       tie=RULES['tie'],reduced=False,atlas=sig(atlas),s0=g['scale'])
    assert not (JOB/'samples').exists()
    print(put5(LOCK,stamp),flush=True)

if __name__=='__main__':lock()
