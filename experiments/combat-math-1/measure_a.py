"""Cross-pass verification and an integer-cluster bootstrap independent of the supplied estimator."""
from ctx import *
import numpy as np
from review import clean
import math
def detail(name):
    path=M/name;rd=M/'read'/name
    rawdone=read(path/'done.json');rec=read(rd/'done.json')
    start=read(path/'start.json')
    assert start['freeze']==hashfile(M/'freeze.json')and start['official']and start['reverse']==(name=='reverse')
    assert start['binary']==frozen()['code_and_cfg']['m'] and rawdone['start']==hashfile(path/'start.json')
    index={};items=[];cache={k:Counter()for k in 'GM'}
    for j,h in enumerate(rec['parts']):
        p=rd/f'{j}.gz';assert hashfile(p)==h
        for r in read(p):
            key=(r['idx'],r['a']);assert key not in index;index[key]=r
    plan=read(M/'plan.json');assert len(index)==rec['pairs']==13440
    assert len(plan)==len(rawdone['shards'])==1920
    mismatch=[]
    for j,c in enumerate(plan):
        file=path/f'{j:04}.gz'
        assert hashfile(file)==rawdone['shards'][j]
        cluster=read(file);assert cluster['cluster']==c and cluster['worker']==((1919-j if name=='reverse'else j)%10)
        for pair in cluster['logs']:
            a=pair[0]['a'];r=index[j,a]
            assert (r['master'],r['i'],r['hp0'],r['hp1'])==(c['master'],c['i'],*c['hp'])
            assert r['order']==''.join(y['arm']for y in pair)
            item={k:r[k]for k in math1.ID};item.update(status='ok',m_path='mixed'if r['M']['fallback']else 'generated')
            full=[]
            for x in pair:
                k=x['arm'];q=r[k]
                assert (q['cpu_ms'],q['wall_ms'],q['loss'])==(x['cpu']/1e6,x['wall']/1e6,x['loss'])
                full.append(sha(raw(clean(x['record']))))
                for step in x['record']['parts']:
                    for ask in step['tries']+([step['previous']]if step['previous']else []):
                        cache[k].update({col:ask[col]for col in ('visits','edges','hits','ns')})
                        cache[k]['calls']+=1
                        cache[k]['max_states']=max(cache[k]['max_states'],ask['states'])
                        cache[k]['max_menus']=max(cache[k]['max_menus'],ask['menus'])
                        cache[k]['max_quote_ns']=max(cache[k]['max_quote_ns'],ask['ns'])
                q['first_ms']=x['first']/1e6;q['full']=full[-1]
                for field in ['init','trace','budget','loss','dead','fallback','cpu_ms']:
                    item[k.lower()+'_'+field]=q[field]
            if full[0]!=full[1]or r['G']['trace']!=r['M']['trace']:mismatch.append([j,a])
            items.append({key:item[key]for key in math1.FIELDS})
    assert all(sum(q[k]['visits']for q in index.values())==cache[k]['visits']for k in 'GM')
    return index,items,cache,mismatch
def boot(index):
    # No averaging by stratum: exactly balanced masters and seven decks per cluster.
    by=defaultdict(lambda:defaultdict(lambda:[0,0,0,0]))
    for row in index.values():
        g=row['G'];m=row['M']
        v=by[row['i'],row['hp0'],row['hp1']][row['master']]
        v[0]+=g['loss']-m['loss'];v[1]+=int(g['cpu_ms']*1e6);v[2]+=int(m['cpu_ms']*1e6);v[3]+=1
    assert len(by)==34
    rng=np.random.Generator(np.random.PCG64(261201));s=np.zeros((10000,3),np.int64)
    rows=[]
    for layer,data in sorted(by.items()):
        assert len(data)==480//len(math1.HP[layer[0]]) and all(x[3]==7 for x in data.values())
        matrix=np.array([v[:3]for _,v in sorted(data.items())],dtype=np.int64)
        rows.extend(matrix)
        for i in range(0,len(s),128):
            end=min(len(s),i+128)
            ix=rng.integers(len(data),size=(end-i,len(data)))
            s[i:end]+=np.sum(matrix[ix],axis=1)
    sums=np.sum(rows,axis=0);jack=sums-np.asarray(rows)
    def band(x,q=(.025,.975)):return np.quantile(x,q,method='linear').tolist()
    return dict(cpu_m_over_g=float(sums[2]/sums[1]),saving_g_minus_m=float(sums[0]/len(index)),
        cpu_ci=band(s[:,2]/s[:,1]),saving_ci=band(s[:,0]/len(index)),
        leave_cpu=band(jack[:,2]/jack[:,1],(0,1)),leave_loss=band(jack[:,0]/(len(index)-7),(0,1)))
def describe(name,rows,i='all',a='all'):
    sample=[r for r in rows if (i=='all'or r['i']==i)and(a=='all'or r['a']==a)]
    r=dict(run=name,i=i,a=a,pairs=len(sample),flips=sum(x['G']['dead']!=x['M']['dead']for x in sample),
           unequal=sum(x['G']['full']!=x['M']['full']or x['G']['trace']!=x['M']['trace']for x in sample))
    for k in 'GM':
        vals=[x[k]for x in sample]
        assert sum(x['cpu_ms']for x in vals)>0
        wall=[x['wall_ms']for x in vals]
        stats={field:sum(x[field]for x in vals)for field in ('loss','dead','cpu_ms','host_ms','plan_ms','env_ms','fallback','steps','segments','interrupt','visits')}
        stats.update(mean_loss=stats['loss']/len(vals),timer_zero=sum(x['cpu_ms']==0 for x in vals),
            host_peak=max(x['peak'][0]for x in vals),planner_peak=max(x['peak'][1]for x in vals),native_peak=max(x['peak'][2]for x in vals),
            total_wall_ms=sum(wall),first_med_ms=statistics.median(x['first_ms']for x in vals),
            wall_p50_ms=statistics.median(wall),wall_p95_ms=float(np.quantile(wall,.95)),wall_p99_ms=float(np.quantile(wall,.99)),
            wall_max_ms=max(wall),serial_rate=len(vals)*1000/sum(wall))
        r.update({k+'_'+field:v for field,v in stats.items()})
    r.update(ratio=r['M_cpu_ms']/r['G_cpu_ms'],saving=(r['G_loss']-r['M_loss'])/len(sample))
    return r
def run(write):
    assert pinned(frozen())
    prior={};cells=[];by=[];data={}
    for name in ('first','reverse'):
        t=time.monotonic()
        index,items,cache,mismatch=detail(name)
        target=M/(name+'-results.csv')
        if write:csv1(target,items)
        assert all(all(str(x[k])==y[k]for k in x) for x,y in zip(items,math1.read(target),strict=True))
        summary=math1.paired(math1.read(M/'plan.csv'),math1.read(target),480)
        fac=boot(index)
        for k in ('cpu_m_over_g','saving_g_minus_m','cpu_ci','saving_ci'):np.testing.assert_allclose(summary[k],fac[k],atol=1e-12,rtol=1e-12)
        all1=describe(name,index.values());by.append(all1)
        for i in ORDER:
            by.append(describe(name,index.values(),i))
            for a in DECK:
                q=describe(name,index.values(),i,a);cells.append(q)
                assert q['pairs']==480 and math.isclose(q['ratio'],summary['cells'][f'{i}-{a}']['cpu_ratio'])
        done=read(M/name/'done.json')
        cold=read(M/'read'/name/'done.json')
        info=dict(official=summary,audit=fac,counters=cache,unequal=mismatch,elapsed=done['elapsed'],cold=cold['elapsed'],
            free=done['free'],size=done['size'],totals=all1,rate=26880/done['elapsed'],results=hashfile(target),
            workers=[read(M/name/f'worker{j}.json')for j in range(10)])
        if prior:
            assert prior.keys()==index.keys()
            for k,v in prior.items():assert v['order']==index[k]['order'][::-1]
            info['reverse_diff']={arm:[list(k)for k,r in index.items()if any(r[arm][field]!=prior[k][arm][field]
                for field in ('trace','init','budget','loss','dead','visits','full','fallback'))]for arm in 'GM'}
        prior=index;data[name]=info
        print(name,summary['discrepancies'],fac,len(mismatch),all1['G_dead'],all1['G_visits'],info['rate'],time.monotonic()-t,flush=True)
    if write:
        csv1(MD/'CELLS.csv',cells);csv1(MD/'ENCOUNTERS.csv',by)
        put1('comparisons.json',data)
        put1(MD/'CONTROL.json',{k:{j:h for j,h in v.items()if j!='workers'}for k,v in data.items()})
    else:assert raw(data)==raw(read(M/'comparisons.json'))
if __name__=='__main__':run(sys.argv[1]=='publish')
