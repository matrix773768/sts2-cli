"""Independent paired estimate from raw ledgers, then compare supplied check5.py on flat CSV."""
from opt import *
import numpy as np
from fractions import Fraction
def ready():
    c=read(J/'confirm.json')['confirm']
    assert hashfile(DOC/'PLAN.csv')==c['plan_sha256']
    for name,sub in [('blind','blind'),('native-review','checked'),('reverse','reverse')]:
        d=read(J/f'{name}.json');assert source(J/sub)==d['files']
    return c
def flatten():
    rows=[];metered=[];keys=set()
    n=len(read(J/'blind.json')['files'])
    for ix in range(n):
        raw_main=read(J/f'blind/{ix:04}.gz')
        raw_cold=read(J/f'reverse/{ix:04}.gz')
        check=read(J/f'checked/{ix:04}.gz')
        for item,other,line in zip(raw_main['entries'],reversed(raw_cold['entries']),check,strict=True):
            key=item['u'];logs=item['logs'];assert other['u']==key
            i,h,j,s,a,cols,fb=line
            assert (i,h,j,s,a)==spec.key(key)and (s,a)not in keys
            keys.add((s,a))
            row={k:key[k]for k in ('i','hp0','hp1','master','a')}
            meter=dict(ix=ix,**row,rotation=key['order'])
            for k,cols1 in zip('pwx',cols,strict=True):
                v=logs[k.upper()];cold=other['logs'][k.upper()]
                assert [v[c]for c in ('tape','paid','digest','history')]==[cold[c]for c in ('tape','paid','digest','history')]
                loss=sum(max(0,b-e)for z in v['paid']for b,e in z)
                assert loss==cols1[0]and cols1[1]==int(loss==64)
                row[k+'_loss']=loss;row[k+'_dead']=cols1[1]
                t=[q-p for p,q in zip(v['before'],v['after'])]
                cpu=t[1]+t[2]-(v['env']if k!='x'else 0)
                assert cpu==cols1[2] and t[0]==v['wall']
                row[k+'_cpu_ms']=cpu/1e6
                meter[k+'_wall']=v['wall']/1e6;meter[k+'_first']=v['first']/1e6
                meter[k+'_env']=v['env']/1e6;meter[k+'_peak']=max(v['peak'])
                meter[k+'_cold']=cold['cpu']/1e6
                meter[k+'_commands']=len(v['tape'])
                meter[k+'_endturn']=v['c'].get('E',0)
                meter[k+'_segments']=cols1[5]
            rec=logs['X']['record'];ctr=Counter(x['status']for x in rec['parts'])
            assert int(rec['fallback'])==fb
            row.update(fallback=fb,status='ok')
            meter.update(keep=ctr['keep'],same=ctr['same'],change=ctr['change'],new=ctr['new'],work=rec['work'],
                attempts=sum(len(x['tries'])for x in rec['parts']),partial=sum(not u['path']for x in rec['parts']for u in x['tries']),
                reveal=logs['X']['c'].get('reveal',0),recycle=logs['X']['c'].get('empty',0),
                replan_post_draw=sum(bool(v.get('previous'))and v['root'][3]<3 and bool(v['tries'])for v in rec['parts']),
                after_draw=sum(v['root'][3]<3 for v in rec['parts']),
                samePW=int(logs['P']['tape']==logs['W']['tape']))
            rows.append(row);metered.append(meter)
    return rows,metered
def boot(rows):
    groups=defaultdict(lambda:defaultdict(dict))
    for r in rows:
        i,h,j,s,a=spec.key(r)
        groups[i,h,j][s][a]=[r['p_loss']-r['x_loss'],r['w_loss']-r['x_loss']]
    assert len(groups)==34
    rng=np.random.Generator(np.random.PCG64(251205))
    runs=10000
    full=np.zeros((runs,7,2));total=np.zeros((7,2));cirows=[];loo=[];local=[];separate={}
    def report(group,arr,b):
        assert arr.shape==(2,)
        bounds=np.quantile(b,[.025,.975],axis=0,method='linear')
        for j,k in enumerate('PW'):cirows.append(dict(group=group,contrast=k+'-X',saving=float(arr[j]),low=float(bounds[0,j]),high=float(bounds[1,j])))
        return bounds
    for label,pool in sorted(groups.items()):
        i,h,j=label;w=1/len(spec.HP[i])
        srt=sorted(pool);n=len(srt)
        u=np.asarray([[pool[s][a]for a in DECK]for s in srt],dtype=np.int16)
        assert u.shape==(n,7,2)
        avg=u.mean(axis=0);total+=avg*(w/4)
        # Different from check5: retain the seven decks through sampling, reduce later.
        res=np.empty_like(full)
        for lo in range(0,runs,250):
            ids=rng.integers(n,size=(250,n))
            res[lo:lo+250]=u[ids].sum(axis=1,dtype=np.int32)/n
        if i not in separate:separate[i]=(np.zeros_like(avg),np.zeros_like(full))
        separate[i][0][:]+=avg*w;separate[i][1][:]+=res*w
        full+=res*(w/4)
        local.extend((i,h,j,s,n,((avg-u[idx]).mean(axis=0)*w/(4*(n-1))),u[idx].mean(axis=0))for idx,s in enumerate(srt))
    mean=total.mean(axis=0)
    for i,h,j,s,n,delta,effect in local:
        loo.append(dict(i=i,hp0=h,hp1=j,master=s,stratum_n=n,p_cluster=effect[0],w_cluster=effect[1],p_without=mean[0]+delta[0],w_without=mean[1]+delta[1]))
    interval=report('All',mean,full.mean(axis=1))
    for i,(a,b) in separate.items():report('i'+str(i),a.mean(axis=0),b.mean(axis=1))
    for j,a in enumerate(DECK):report('a'+str(a),total[j],full[:,j])
    for name,encs in [('solo',[0,4]),('duo',[7,19])]:
        report(name,np.mean([separate[l][0]for l in encs],axis=(0,1)),np.mean([separate[l][1]for l in encs],axis=(0,2)))
    for name,indices in [('draw',[3,5,6]),('no_draw',[0,1,2,4])]:
        report(name,total[indices].mean(axis=0),full[:,indices].mean(axis=1))
    return mean,interval,cirows,loo
def nearest(v,q):return sorted(v)[math.ceil(len(v)*q)-1]
def aggregate(rows,timings):
    groups=defaultdict(list);arms=[];scores=[]
    for row,time0 in zip(rows,timings):
        i=row['i'];a=row['a']
        labels=['All','i'+str(i),'a'+str(a),'solo'if i in (0,4)else 'duo','draw'if a in (4,10,22)else 'no_draw','fallback'if row['fallback']else 'active',cell(i,a)]
        for key in labels:groups[key].append(dict(row,**time0))
    for group,items in groups.items():
        count=len(items)
        def col(key):return [r[key]for r in items]
        def sm(key):return sum(col(key))
        x=dict(group=group,n=count,fallback=sm('fallback'),interrupted_quotes=sm('partial'),samePW=sm('samePW'))
        for k in ('keep','same','change','new','reveal','after_draw','replan_post_draw','attempts','work','recycle'):x[k]=sm(k)
        for k in 'pwx':
            label=k+'_'
            x[k+'_mean']=sm(label+'loss')/count;x[k+'_deaths']=sm(label+'dead')
            if k!='x':
                diff=[r[label+'loss']-r['x_loss']for r in items]
                x.update({label+'saving':sum(diff)/count,label+'best':max(diff),label+'worst':min(diff),
                    label+'saved':sum(r[label+'dead']>r['x_dead']for r in items),label+'lost':sum(r[label+'dead']<r['x_dead']for r in items),
                    label+'better':sum(d>0 for d in diff),label+'worse':sum(d<0 for d in diff)})
            v=dict(group=group,arm=k.upper(),n=count,total_cpu=sm(label+'cpu_ms')/1000,total_env=sm(label+'env')/1000,
                zero_ticks=col(label+'cpu_ms').count(0),max_process_bytes=max(col(label+'peak')),cold_cpu=sm(label+'cold')/1000,
                commands=sm(label+'commands'),ends=sm(label+'endturn'),segments=sm(label+'segments'))
            for m in ('cpu_ms','wall','first'):
                vals=col(label+m)
                for pos,q in [('med',.50),('p95',.95),('p99',.99),('max',1.)]:v[m+'_'+pos]=nearest(vals,q)
                v[m+'_mean']=sum(vals)/count
            arms.append(v)
        x.update(cpuXP=sm('x_cpu_ms')/sm('p_cpu_ms'),cpuXW=sm('x_cpu_ms')/sm('w_cpu_ms'),coldXP=sm('x_cold')/sm('p_cold'),grossXP=(sm('x_cpu_ms')+sm('x_env'))/(sm('p_cpu_ms')+sm('p_env')))
        scores.append(x)
    return arms,scores
def run():
    c=ready();rows,timings=flatten()
    head=(PACK/'results.csv').read_text('utf-8-sig').strip().split(',')
    sheet('RESULTS',[{k:v[k]for k in head}for v in rows]);sheet('MEASURES',timings)
    mean,bounds,ci,loo=boot(rows)
    arms,scores=aggregate(rows,timings)
    for n,z in [('LATENCY',arms),('SCORES',scores),('CI',ci),('CLUSTERS',loo)]:sheet(n,z)
    supplied=orjson.loads(subprocess.check_output([sys.executable,'-B',str(HOME/'check5.py'),'paired',c['tier'],str(DOC/'PLAN.csv'),str(DOC/'RESULTS.csv')]))
    assert np.allclose(supplied['savings'],mean,rtol=0,atol=1.e-12)and np.allclose(supplied['ci95'],bounds.T,rtol=0,atol=1.e-12)
    assert abs(supplied['cpu_x_over_p']-scores[0]['cpuXP'])<1e-10
    assert supplied['deaths_PWX']==[scores[0][k+'_deaths']for k in 'pwx']
    assert supplied['fallback_count']==scores[0]['fallback']
    assert all(abs(float(Fraction(sum(r[k+'_loss']-r['x_loss']for r in rows),len(rows)))-v)<1e-12 for k,v in zip('pw',mean))
    publish('PAIRED.json',supplied)
    store('primary.json',dict(at=now(),summary=supplied,input=hashfile(DOC/'RESULTS.csv'),checked=hashfile(J/'native-review.json'),reversed=hashfile(J/'reverse.json')))
    print(supplied,scores[0],now())
if __name__=='__main__':run()
