"""Post-lock DEV only. Same architecture, same public entries, four times the fuel."""
from panel11 import *
class Deeper(Tree):
    def decide(self,g,s,index):
        def budget(n):
            assert n==58
            return ft.limb(4*n)
        fn=Tree.decide
        scope=types.SimpleNamespace(**dict(vars(ft),limb=budget))
        return types.FunctionType(fn.__code__,dict(fn.__globals__,ft=scope))(self,g,s,index)
def work(jobs):
    with closing(Deeper())as lab:
        for j,pair in jobs:
            key=f'dev/fuel232/{j}.gz'
            if (OUT/key).exists():continue
            req,_=oldmath.sample('dev',*pair)
            z=lab.play(req)
            assert not z['bars']
            save(key,orjson.dumps(z))
    return len(jobs)
def dev():
    return [(j,p)for j,p in enumerate(api.cohort('dev',192)['1Boss'])
        if not get(f'dev/expanded/1Boss-{j}.gz')['bars']]
def measure(n):
    locked()
    jobs=dev()
    assert len(jobs)==61 and 1<=n<=5
    with ProcessPoolExecutor(max_workers=n,mp_context=get_context('spawn'))as pool:
        tasks=[pool.submit(work,jobs[i::n]) for i in range(n)]
        info('development only',sum(t.result()for t in tasks))
def report():
    data=[]
    assert digest(ten.OUT/'inventory.gz')==ten.get('closed.json')['inventory']['sha256']
    manifest=ten.get('inventory.gz')
    with closing(api.pv.g.Probe('g3'))as pr:
        for j,pair in dev():
            req,_=oldmath.sample('dev',*pair)
            key=f'scout/1Boss-{j}.gz'
            assert digest(ten.OUT/key)==manifest['run01/'+key]['sha256']
            p=ten.get(key)
            r=dict(j=j,enc=p['enc'],P=p['settled'])
            assert p['cell']=='1Boss'and p['j']==j
            for k,label in [('58',f'expanded/1Boss-{j}'),('232',f'fuel232/{j}')]:
                z=get(f'dev/{label}.gz');x=z['math']
                frames=pr(**req,init=True,actions=x['tape'])
                assert api.pv.g.sha(api.pv.g.raw(frames[0]))==p['public'] and len(frames)==len(x['tape'])+1
                paid=[sum(max(0,a-b)for a,b in fr['paid'])for fr in frames[1:]]
                r['E'+k]=r['work'+k]=r['first'+k]=''
                r['gap'+k]=z.get('failed','')
                if z.get('failed'):continue
                assert x['paid']==paid and x['settled']==frames[-1]['settled']
                r['E'+k]=x['settled'];r['work'+k]=sum(q['extra_fuel']for q in x['quotes'])
                r['first'+k]=x['tape'][0]
            data.append(r)
    write(DOC/'DEV_DEPTH.csv',csvbytes(data))
    for name in ['ALL']+sorted({v['enc']for v in data}):
        rows=[v for v in data if name in ('ALL',v['enc'])]
        paired=[v for v in rows if not v['gap232']]
        if paired:
            info(name,len(paired),len(rows),[sum(r[k]>0 for r in paired)for k in ('P','E58','E232')],
              [round(mean(r[k]for r in paired),3)for k in ('P','E58','E232')],
              sum(r['first58']!=r['first232']for r in paired))
if __name__=='__main__':
    if len(sys.argv)>1:measure(int(sys.argv[1]))
    else:report()
