"""Intervene only inside the frozen window. ACT2-1 conditional C and layered B proofs."""
from live import *
from cards import fast
rr=paired.rr
def cost():
    proc=rr.LAYER.proc
    return cpu()+(arena.own_account(proc._handle)[0] if proc else 0)
def restore(r):
    d0=fast(r['trace']);a=fast(d0['world'])['a'][W];w=a['world'];e=entry(r['j'])
    assert d0['seed']==e['seed']==r['seed'] and a['certified'] and a['tensor']==WEIGHT['hash']
    t=r['step'];view=d0['rows'][W][t];menu=next(x for x in w['search_log'] if x['step']==t)
    job=dict(e['job'],prefix=e['prefix']+w['tape'][:t])
    paired.select(W)
    actual,_=nv.LAB.run(dict(job,audit_root_public=True,one_step=True),'B2-NBC')
    public=actual['audit_root_public'];u=public['board']
    assert view['menu']==public['menu'] and u['powers']==view['power']
    assert all(view[k]==u[k] for k in ['turn','energy','hp','block'])
    assert [[c['kind'],c['level'],c['card_type'],c['cost']] for c in u['hand']]==view['hand']
    options=[]
    for name,i in [('current',r['deploy']),('alternative',r['alt'])]:
        path=r[name];o=dict(id=name,path=path,family='single')
        if r['window']=='menu':
            x=menu['options'][i];assert x['actions']==path
            o.update(endpoint=x['end'],family='menu')
        else:assert len(path)==1 and path[0]!=public['masked']
        options.append(o)
    return dict(id=r['id'],job=job,candidates=options),public
def fork(task):
    stage,r,keys=task
    p=Z/stage/'forks'/(r['id']+'.json.gz')
    if p.exists():
        x=obj(p);assert x['r']==r and x['keys']==keys and x['certified'];return pin(p)
    safe();start=time.perf_counter();total=cost()
    record=dict(r=r,keys=keys,results=[],certified=False)
    try:
        root,public=restore(r);record.update(root=root,public=public)
        assert r['seed'] not in keys
        for i,key in enumerate(keys):
            outer=[];nested=[]
            batch=dict(key=key,runs={});record['results'].append(batch)
            for c in root['candidates'][::(-1 if i%2 else 1)]:
                paired.select(W)
                run,proof,sub=rr.continuation(root,c,key,public)
                batch['runs'][c['id']]=run
                run.update(version=W,lanes=dict(nv.LAB.calls))
                assert proof is not None,run.get('failure')
                assert all(k.startswith(W+'/2/'+root['job']['room']+'/') for k in run['lanes'])
                f=run['settlement'];assert run['Y']==(f['hp'] if f['win'] else 0)
                assert run['tape'][:len(c['path'])]==c['path']
                assert all(q['step']>=len(c['path']) for q in run['search'])
                run['boundary']=dict(forced=len(c['path']),first_C=f['cs'][0][0] if f['cs'] else None,
                    next_search=run['search'][0]['step'] if run['search'] else None)
                outer.append((run,proof));nested.extend(sub)
            batch['counts']=rr.check(outer,nested)
            assert all(a['verified'] for a,_ in outer+nested)
        record.update(certified=True,cpu_ns=cost()-total,wall=time.perf_counter()-start)
        return put(p,record)
    except Exception:
        record['error']=traceback.format_exc()
        print(r['id'],record['error'][-1100:],flush=True)
        put(Z/'errors'/f'{stage}-{r["id"]}-{time.time_ns()}.json.gz',record)
        raise
def main(stage):
    safe()
    base=Z/stage;path=base/'allocation.json';plan=read(path);scale=read(Z/'scale.json')
    assert stage in ('pilot','main','confirm','extra')
    n={'pilot':2,'main':scale['k'],'confirm':scale['holdout'],'extra':scale['k']}[stage]
    roots=plan['roots']
    keys={r['id']:[rr.sample(r,'CE0-choice-v1/'+stage,i) for i in range(n)] for r in roots}
    prior={f'{k}/{i}':v for k in ('pilot','main','extra') if k!=stage and (Z/k/'keys.json').exists()
           for i,v in read(Z/k/'keys.json')['keys'].items()}
    sequence=sum(list(keys.values())+list(prior.values()),[])
    assert len(sequence)==len(set(sequence))
    lock=stable(base/'keys.json',dict(plan=pin(path),keys=keys,source=sha(Path(__file__))))
    t=time.perf_counter();out=[]
    with ProcessPoolExecutor(2 if stage=='pilot' else 6,initializer=setup_e,initargs=(True,)) as pool:
        for i,ref in enumerate(pool.map(fork,[(stage,r,keys[r['id']]) for r in roots]),1):
            out.append(ref)
            if i==1 or i%8==0:print(stage,i,round(time.perf_counter()-t,1),free(),flush=True)
    print(put(base/'forks.json',dict(refs=out,keys=lock,wall=time.perf_counter()-t)),flush=True)
if __name__=='__main__':main(sys.argv[1])
