from live12 import *
def part(label,tag,cases,diff):
    with closing(Live(tag))as lab,closing(api.pv.Verify())as v:
        for c,j,pair in cases:
            key=f'dev/{label}/{c}-{j}.gz'
            guard()
            if (OUT/key).exists():continue
            r=api.pv.from_p2(v.probe,'dev',pair)
            req=api.hdr(r['prefix'])
            x=lab.run(req,inspect=diff,trace=False)
            if x['status']=='complete':
                u=x['result']
                try:v.independent(r,u)
                except AssertionError as ex:
                    x.update(status='gap',trace=traceback.format_exc()[-1400:],failed='replay')
            if x['status']=='gap':info(c,j,x['failed'],x.get('trace','')[-300:])
            save(key,orjson.dumps(x))
    return len(cases)
def run(label,tag,mode,num,n):
    verify()
    assert label.isidentifier() and 1<=n<=6
    pool=api.cohort('dev',192)
    blocked={(c,j) for c,j,_,bars,*_ in get('dev/scan192.gz') if bars}
    cases=[]
    for c in CELLS:
        if mode=='pressure' and c not in ('1Boss','2Boss','2Elite','1Elite'):continue
        if mode=='first'and c not in CELLS[:4] or mode=='next'and c not in CELLS[4:]:continue
        choices=[(c,j,p)for j,p in enumerate(pool[c])if j<192 and
           (mode in ('all','pressure') or c in CELLS[4:] or (c,j) in blocked)]
        cases.extend(choices[:num])
    cases.sort(key=lambda t:t[1])
    save(f'dev/{label}.json',dict(tag=tag,code=digest(binary(tag)),mode=mode,scope=num,n=n,at=now()))
    with ProcessPoolExecutor(max_workers=n,mp_context=get_context('spawn'))as ex:
        fs=[ex.submit(part,label,tag,cases[i::n],mode=='check') for i in range(n)]
        info(label,sum(f.result()for f in fs))
def summary(name):
    data=defaultdict(list)
    for f in sorted((OUT/'dev'/name).glob('*.gz')):
        x=read(f)
        if x['status']!='complete':
            print(f.stem,x.get('failed'));continue
        y=x['result']
        z=y.get('rows',[])
        qs=[r['s']for r in z if r['s']]
        k='scout/'+f.name
        p=ten.get(k)['settled']if (ten.OUT/k).exists()else None
        cost=y.get('wall',x.get('tree_ns',0))/1e9
        data[f.name.split('-')[0]].append((y['settled'],p,cost,sum(q['steps']for q in qs),
            sum(q['commits']for q in qs),sum(q['work']['checks']for q in qs),len(qs),
            sum(1 for q in qs if q['risk']and q['risk'][0][0]!=q['risk'][0][1])))
    for c,v in sorted(data.items()):
        p=[q for q in v if q[1]!=None]
        print(c,len(v),sum(q[0]>0 for q in v),'paired',len(p),sum(q[0]>0 for q in p),sum(q[1]>0 for q in p),
          round(mean(q[0]-q[1]for q in p),2)if p else '-',*[round(mean(q[k]for q in v),2) for k in range(2,8)])
if __name__=='__main__':
    if len(sys.argv)==2:summary(sys.argv[1])
    else:run(*sys.argv[1:4],*map(int,sys.argv[4:]))
