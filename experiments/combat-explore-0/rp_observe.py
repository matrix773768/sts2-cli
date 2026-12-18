from observe import *
def inspect(task):
    phase,j=task;dest=Z/phase/'routes'/f'{j}.json.gz'
    if dest.exists():return pin(dest)
    world=Z/phase/'worlds'/f'{j}.json.gz'
    while not world.exists():
        safe();time.sleep(2)
    data=obj(world);e=obj(open_pin(data['entry']));s=e['seed'];at=e['start']
    answers={}
    for name,ans in data['a'].items():
        w=ans['world'];logs=w['search_log']
        seq=e['prefix']+w['tape']
        m={str(q['step']+at):paths(q) for q in logs}
        view=project(s,seq,m)
        rows=[view[k] for k in range(at,len(seq))]
        assert len(rows)==len(w['tape'])
        for x,a in zip(rows,w['settled'][0]['actions'],strict=True):
            validate(x,seq);assert [x['i']-at,x['raw'],x['name']]==a
        for q in logs:
            r=rows[q['step']]
            assert len(r['paths'])==len(paths(q))
            assert r['raw']==w['tape'][q['step']]
        answers[name]=rows
    return put(dest,dict(world=pin(world),seed=s,j=j,rows=answers))
if __name__=='__main__':
    phase=sys.argv[1]
    seq=read(Z/'sampling.json')['phases'][phase]
    if phase=='main':seq=seq[:read(Z/'scale.json')['n']]
    t=time.perf_counter();refs=[]
    with ProcessPoolExecutor(4,initializer=init,initargs=(True,)) as pool:
        for i,r in enumerate(pool.map(inspect,[(phase,j) for j in seq]),1):
            refs.append(r)
            if i in (1,len(seq)) or i%64==0:print(i,round(time.perf_counter()-t,1),free(),flush=True)
    print(put(Z/phase/'routes.json',dict(refs=refs,wall=time.perf_counter()-t)),flush=True)
