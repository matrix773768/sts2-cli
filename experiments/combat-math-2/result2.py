"""Publish raw root timing and independently sum stratified cluster totals."""
from cm2 import *
import numpy as np
def band(v):return np.quantile(v,[.025,.975],method='linear').tolist()
def second(rows,name):
    subset=[r for r in rows if r['order']==name]
    rng=np.random.Generator(np.random.PCG64(261202));boots=np.zeros((10000,4,2),np.int64)
    allsum=np.zeros((4,2),np.int64)
    for i in ORDER:
        block=[x for x in subset if x['enc']==i]
        array=np.array([[[x['w0_ns'],x['c_ns']]for x in sorted((x for x in block if x['cell']==k),key=lambda x:x['master'])]for k in CELLS],dtype=np.int64)
        assert array.shape==(4,120,2);allsum+=array.sum(axis=1)
        for j in range(0,10000,128):
            ix=rng.integers(0,120,(min(128,10000-j),120))
            boots[j:j+len(ix)]+=np.swapaxes(array[:,ix,:].sum(axis=2),0,1)
    def ratio(a,b):return dict(c_over_w0=float(a[1]/a[0]),ci95=band(b[:,1]/b[:,0]))
    return {**{k:ratio(allsum[j],boots[:,j])for j,k in enumerate(CELLS)},'all':ratio(allsum.sum(axis=0),boots.sum(axis=1))}
def main():
    f=unlock();review=verified('audit')
    rawrows=[q for p in review['files']for q in read(Z2/p)]
    assert len(rawrows)==1920
    expected={(p['enc'],p['master'],k)for p in read(Z2/'grid.json')for k in CELLS}
    plan=[];runs=[];table=[];diff=[]
    for r in sorted(rawrows,key=lambda r:(r['key']['enc'],r['key']['master'],CELLS.index(r['key']['cell']))):
        z={k:r['key'][k]for k in math2.PLAN};expected.remove((z['enc'],z['master'],z['cell']));plan.append(z)
        for name,v in r['values'].items():
            item=dict(z,order=name,repeats=f['paired_repeats'])
            extra={}
            for arm,k in [('w','w0'),('c','c')]:
                logs=[q for q in v if q['arm']==arm];assert len(logs)==item['repeats']
                item[k+'_ns']=sum(x['timing'][0] for x in logs)
                extra[k+'_cpu']=sum(x['timing'][1]for x in logs)
                extra[k+'_solve_ns']=sum(x['timing'][2]for x in logs)
                extra[k+'_peak']=max(x['timing'][3]for x in logs)
                for a,b in zip(['nodes','edges','leaves','memo','hits'],logs[0]['counts'],strict=True):extra[k+'_'+a]=b
            for arm,k in [('w','w0'),('c','c')]:
                item[k+'_status']=next((x['status']for x in v if x['arm']==arm and x['status']!='ok'),'ok')
            item.update(e1=int(all(x['e1']for x in v)),witness=int(all(x['witness']for x in v)),bypass=0)
            if not item['e1']or not item['witness']:diff.append(item)
            assert list(item)==math2.RUN
            runs.append(item)
            table.append(dict(item,**extra,action=r['cold'].get('act'),value=r['cold'].get('lo'),outcomes=r['observations']))
    assert not expected
    sheet2('plan.csv',plan);sheet2('results.csv',runs)
    sheet2(D2/'PLAN.csv',plan);sheet2(D2/'RESULTS.csv',runs)
    sheet2(D2/'ROOT-TIME.csv',[{k:v for k,v in row.items()if k!='outcomes'}for row in table])
    assert not diff,(len(diff),diff[:1])
    stats=math2.audit(math2.read(Z2/'plan.csv',math2.PLAN),math2.read(Z2/'results.csv',math2.RUN),120)
    costs=[]
    for name in ('first','reverse'):
        alt=second(runs,name)
        for k in [*CELLS,'all']:
            np.testing.assert_allclose([alt[k]['c_over_w0'],*alt[k]['ci95']],[stats[name][k]['c_over_w0'],*stats[name][k]['ci95']],rtol=1e-12)
            chunk=[r for r in table if r['order']==name and (k=='all'or k==r['cell'])]
            v=dict(order=name,cell=k,n=len(chunk),ratio=alt[k]['c_over_w0'],low=alt[k]['ci95'][0],high=alt[k]['ci95'][1])
            for arm in ('w0','c'):
                v.update({arm+'_'+key:sum(x[arm+'_'+key]for x in chunk)for key in ('ns','solve_ns','cpu','nodes','edges','leaves','memo','hits')})
                v[arm+'_peak']=max(x[arm+'_peak']for x in chunk)
                times=np.array([x[arm+'_ns']/x['repeats']/1e6 for x in chunk])
                for p in (50,95,99,100):v[arm+f'_p{p}_ms']=float(np.percentile(times,p))
                v[arm+'_mean_ms']=float(times.mean())
            costs.append(v)
    spent={k:read(Z2/k/'done.json')for k in ('first','reverse','audit')}
    meta=dict(summary=stats,integrity='all-ok',stages={k:{a:v for a,v in d.items()if a!='files'} for k,d in spent.items()})
    save('main.json',meta);save(D2/'MAIN.json',meta);sheet2(D2/'PERF.csv',costs)
    print(stats)
if __name__=='__main__':main()
