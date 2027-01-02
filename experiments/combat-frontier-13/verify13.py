"""Read-only cross checks for partitions, freeze chain and paired runs."""
from base13 import *
def controls():
    from intake13 import access
    ok,pin,blocked=access()
    assert pin==stage('start')['protected'] and len(blocked)==35
    from cache13 import batches,checkset
    h11=H.parents[1]/'combat-frontier-11/first'
    people=defaultdict(dict);aliases={}
    for r in [*[r for i,r,t in read(h11/'fixed.gz')],*[r for r,b in read(h11/'panel-hard.gz')],
              *[r for r,b in read(ROOT/'combat-frontier-12/panels/pilot.gz') if r['cell'] in CELLS]]:
        file=H.parents[1]/f"combat-tree-8-night/run01/p2/dev/{r['i']:04}.gz"
        assert digest(file)==r['prefix']
        k=sha(read(file)['master'].encode())
        assert k not in ok
        assert aliases.setdefault(k,r['donor'])==r['donor']
        assert people[r['split']].setdefault(r['donor'],k)==k
        if r['split']=='battle':assert stage('full')['aliases'][r['donor']]==k[:16]
    assert len(aliases)==sum(map(len,people.values()))==len(set(aliases.values()))
    stats={};ids={};groups=set()
    import library2
    db=library2.Dataset(verify=True)
    assert len(db.bykey)==256843 and db.n==1184170 and len(db.pool)==72950
    for name in ('train','tune','report'):
        cfg=checkset(name)
        chosen=[];owners=set();cell=Counter();unseen=set();base=set()
        for c,o,k,i,b,y in batches(name):
            assert o in ok and group(o)==name
            _,entry,u,g,src,n,_=db.bykey[k][1][0]
            assert g==c and u==o and entry not in blocked and 0<=i<n
            assert type(y)is int and set(b)==library2.FIELDS and (k,i)not in base
            assert 'NoDraw'not in dict(b['powers'])
            base.add((k,i));chosen.append((c,o,k,i));owners.add(o);cell[c]+=1
            if name!='train':assert (c,o)not in unseen;unseen.add((c,o))
            if name=='report':ids[sig([k,i])]=[c,o,y]
        assert sig(chosen)==cfg['selection'] and cell==cfg['rows']
        assert not owners&groups;groups.update(owners)
        assert len(owners)==cfg['ancestors']
        if name=='train':assert len(owners)==stage('start')['members']['train'] and len(base)==262144
        stats[name]=[len(owners),cell]
        print(name,stats[name],flush=True)
    for line in (W/'predictions.jsonl').read_bytes().splitlines():
        r=orjson.loads(line);assert ids.pop(r['uid'])==[r['cell'],r['owner'],r['y']]
    assert not ids and len(groups)<=72950
    d=stage('design');model=stage('models')
    trained={}
    for seed in d['seeds']:
        pair=[]
        for arm in d['arms']:
            name=arm+str(seed);a=read(W/f"learn/{model['run']}/{name}.gz")
            assert a['exposure']==model['exposure'][name] and a['used']=={'1':2048,'4':2048,'16':4096}
            assert a['epochs'][-1]['step']==8192 and len(a['epochs'])==4
            for e in a['epochs']:
                p=W/e['file'];assert digest(p)==e['sha'] and digest(p.with_suffix('.bin'))==e['tune']
                assert e['score']==sum(e['mse'])/2
            assert min(a['epochs'],key=lambda e:e['score'])==model['weights'][name]
            pair.append([a['initial'],a['exposure']])
            trained[name]=dict(start=pair[-1],steps=sum(a['used'].values()),seconds=a['seconds'])
        assert pair[0]==pair[1]
    assert stage('models')['stamp']['at']<stage('data_report')['initial']['at']
    assert stage('rosters')['stamp']['at']<stage('common_lock')['stamp']['at']<stage('choices')['stamp']['at']
    freeze('control',n=stats,people=people,training=trained,protect=pin,base=SEAL,omitted=len(blocked))

def prices():
    """End-to-end from already public boards. Include stable keys, packing and HP conversion."""
    import numpy as np
    from cache13 import batches
    from learn13 import load,torch,Frame
    torch.set_num_threads(3);torch.use_deterministic_algorithms(True)
    boards=[b for c,u,k,i,b,y in batches('report')]
    domain=stage('design')['banks'][0]
    with np.load(W/'natural.npz',allow_pickle=False)as data:p=data['pred']
    results={};sizes=[];start=time.perf_counter
    with torch.inference_mode():
        for z,seed in enumerate((1313,1314)):
            m=load('H',seed)
            for k in ((0,1,4,16)if not z else (16,4,1,0)):
                scores=[];ticks=[]
                for begin in range(0,len(boards),128):
                    bs=boards[begin:begin+128]
                    t=start();q=Frame(bs,True)
                    t1=start();x=q.args(list(range(q.size)),k,domain=domain)
                    t2=start();y=m(x)[1]
                    t3=start();vals=[b['hp']-v for b,v in zip(bs,y.tolist(),strict=True)]
                    t4=start()
                    scores.extend(vals)
                    ticks.append([t1-t,t2-t1,t3-t2,t4-t3,t4-t])
                loss=np.array([b['hp']-v for b,v in zip(boards,scores,strict=True)])
                np.testing.assert_allclose(loss,p[:,z,0,[0,1,4,16].index(k)],rtol=.00002,atol=.0003)
                results.setdefault(k,[]).extend(ticks)
                print(seed,k,np.round(np.sum(ticks,0)*1e6/len(boards),2),flush=True)
    meta={k:(np.sum(rows,0)*1e6/(len(boards)*2)).tolist() for k,rows in results.items()}
    print(meta)
    freeze('raw_cost',samples=len(boards),batch=128,threads=3,domain=domain,us=meta,
        parts=['frame_with_key','pack_and_sample','forward','to_hp','overall'],ticks=results)

def extra():
    import effects13
    ctrl=read(W/'checked/cost.gz');original=read(W/'outcome/whole.gz')
    rows=[]
    for v,u in zip(original['rows'],ctrl['rows'],strict=True):
        assert v['c']==u['c'] and v['donor']==u['donor'] and v['i']==u['i']
        assert v['hp']['H16']==u['hp']['H16'] and v['seq']['H16']==u['seq']['H16']
        rows.append(dict(v,hp=dict(v['hp'],Plus=u['hp']['Plus']),seq=dict(v['seq'],Plus=u['seq']['Plus'])))
    print('control - Plan',contrast:=effects13.effect(rows,('Plus','Plan'),True))
    freeze('cost_control',delta=contrast,previous=digest(W/'checked/cost.gz'))
