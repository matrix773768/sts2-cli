"""Read and cross-check the immutable receipts in a separate process.
Summaries here use independent, explicit scalar formulas."""
from coldss import *
from statistics import fmean
from collections import defaultdict
import ast,csv,io,zipfile,math,json,runpy
from fixedss import seedvalue
from metrics_guard_ss import safety
def table(name):
    return list(csv.DictReader(io.StringIO((DOC/(name+'.csv')).read_text('utf8'))))
def near(x,y,tol=1e-7):
    assert math.isclose(float(x),float(y),rel_tol=0,abs_tol=tol),(x,y)
def held_check():
    receipts=get('verify/held/cold.json')
    assert not receipts['bad']and receipts['groups']==membership()
    assert receipts['counts']['fights']==6188
    for path,h in receipts['files'].items():assert digest(OUT/path)==h
    flat={(t['id'],t['method']):t for t in table('NATIVE')}
    assert len(flat)==6188
    for r in panel('held'):
        v=get(f"native/held/{r['id']}.gz")
        for name,x in v['runs'].items():
            a=flat[r['id'],name]
            z=x['result']
            assert x['status']==a['status']=='complete'
            assert [int(a[k])for k in ['hp','win','paid','pots']]==[z['settled'],int(z['won']),z['paid'],z['drink']]
            assert a['tape']==sha(raw(z['tape']))[:16]and a['donor']==v['r']['donor']
            near(x['ns']/1e6,a['ms'],.0001)
    for row in table('COMBAT'):
        if row['group']not in ('all','H','M'):continue
        q=[v for (k,u),v in flat.items()if u==row['method']and row['group']in ('all',v['code'])]
        assert int(row['n'])==len(q)and sum(int(t['win'])for t in q)==int(row['win'])
        near(row['hp'],fmean(float(t['hp'])for t in q),.0001)
    for row in table('PAIRS'):
        if row['group']not in ('all','H','M'):continue
        q=[(v,flat[k,row['new']])for (k,u),v in flat.items()if u==row['old']and row['group']in ('all',v['code'])]
        assert len(q)==int(row['n'])
        assert sum(a['win']<b['win']for a,b in q)==int(row['rescue'])
        assert sum(a['win']>b['win']for a,b in q)==int(row['lost'])
        near(row['hp'],fmean(int(b['hp'])-int(a['hp'])for a,b in q),.0001)
        common=[int(b['paid'])-int(a['paid'])for a,b in q if a['win']==b['win']=='1']
        near(row['paid'],fmean(common),.0001)
    assert get('verify/solo.json')['stats']['verified']==260
    for k,h in get('verify/solo.json')['files'].items():assert digest(OUT/k)==h
    return receipts['counts']
def redact_audit():
    counts=Counter()
    from tickets import redact
    for label in ['h48','mcH','smallH']:
        root=OUT/'guess'/label
        c=read(root/'commit.json')
        assert c['worker']==digest(HOME/'predictss.py')and c['broker']==digest(HOME/'tickets.py')
        for key,h in c['files'].items():
            f=root/(key+'.gz');assert digest(f)==h
            q=read(f);src=OUT/'grid'/label/f.name
            assert digest(src)==q['hash']
            a=read(src);assert a['r']['group']=='held'
            obs=list(map(redact,a['data']['arms']))
            assert q['view']==sha(orjson.dumps(obs))
            assert all(set(row[4])=={'x','h'} for side in obs for row in side if row[4])
            assert len(q['pred'])==len(c['options'])
            for sel,n,ids,y,out in q['pred']:
                for j in range(2):
                    assert len(set(ids[j]))==len(ids[j])<=n
                    assert out[j]['grid']==out[j]['mask']
                    for i,d in zip(ids[j],y[j],strict=True):
                        a0=a['data']['arms'][j]['rows'][i][4]
                        near(d,a0['deep']-a0['base'])
                        assert not a0['end']
                    counts['queried']+=len(y[j])
            counts['masked_'+label]+=1
    for path in ['prediction/hmfit','restricted/h12']:
        d=OUT/path
        c=read(d/'commit.json')
        assert len(c['files'])==504
        for k,h in c['files'].items():
            f=d/(k+'.gz')
            assert digest(f)==h
            x=read(f)
            assert digest(OUT/'grid/h48'/f.name)==x['hash']
    return counts
def prove_sparse():
    results=defaultdict(list)
    for f in sorted((OUT/'restricted/h12').glob('*.gz')):
        q=read(f)
        data=get('grid/h48/'+f.name)
        sides=data['data']['arms']
        assert len(q['views'])==20
        for fold,method,n,seen,chose,news,bids in q['views']:
            if n!=3 or method!='uniform':continue
            truth=0.;pred=Counter()
            for j,sign in enumerate([1.,-1.]):
                a=sides[j];rows=a['rows']
                buy=[rows[i]for i in seen[j]]
                assert len(buy)<=12
                if a['full']:
                    truth+=sign*sum((h-l)*(z['via']+z['deep'])for l,h,_,_,z in rows)
                else:
                    grid=[i for i,v in enumerate(rows)for _ in range(int(.5+v[2]*48))]
                    assert len(grid)==48 and sorted(set(grid[fold::4]))==seen[j]
                    truth+=sign*fmean(rows[ix][4]['deep']+rows[ix][4]['via']for t,ix in enumerate(grid)if t%4!=fold)
                center=chose[j]
                assert len(set(center))==len(center)<=3
                by=fmean(buy[i][4]['base']for i in center)if center else 0.
                dy=fmean(news[j])if center else 0.
                b0=own=borrow=0.
                for i,(l,h,_,_,v)in enumerate(buy):
                    L=.5*(buy[i-1][1]+l)if i else 0.
                    R=.5*(buy[i+1][0]+h)if i+1<len(buy)else 1.
                    b0+=(R-L)*(v['base']+v['via'])
                    if i in center:
                        d=v['deep']-v['base']
                        near(d,news[j][center.index(i)])
                        own+=(h-l)*d+(R-L-h+l)*max(-3.,min(3.,d))
                    elif not v['end']and center:
                        borrow+=(R-L)*max(-v['base'],dy+.5*(by-v['base']))
                near(bids[j][0],b0)
                near(bids[j][1]['draw'],own)
                near(bids[j][1]['fit'],own+borrow)
                for m,adj in [('draw',own),('fit',own+borrow)]:pred[m]+=sign*(b0+adj)
            for method,value in pred.items():
                reg=max(0.,-truth if value>1.e-8 else truth)
                results[method].append((abs(truth-value),int(reg>1.e-8),reg))
    for method,seq in results.items():
        assert len(seq)==2016
        row=next(e for e in table('SPARSE')if e['series']=='h12'and e['policy']=='uniform'and e['method']==method and e['k']=='3')
        for name,x in zip(['abs','miss','regret'],zip(*seq)):near(row[name],fmean(x),1e-6)
    return len(results['fit'])
def independent_pairs(version,n):
    plan=get('cont/'+version+'/plan.json')
    folder=OUT/'cont'/version
    primary=table(version.upper()+'_IMPACT');numbers=Counter()
    trial={}
    for e in plan['rows']:
        columns=[]
        for f in sorted((folder/'full').glob(e['r']['key']+'-*.gz')):
            q=read(f);item=q['record']
            assert q['offset']==len(columns) and item['start']==e['base']+4096*len(columns)
            assert all(0<=v[4]<4096 for col in item['runs']for v in col)
            columns.extend(item['runs'])
        assert len(columns)==n
        numbers['trajectories']+=n*len(e['ids'])
        numbers['moves']+=sum(b[2]for col in columns for b in col)
        numbers['decisions']+=sum(b[3]for col in columns for b in col)
        assert not any(x[0]is None for col in columns for x in col)
        trial[e['r']['key']]={name:tuple(col[e['ids'].index(j)][0]for col in columns)for name,(j,h)in e['items'].items()}
    for row in primary:
        if row['cohort']!='all':continue
        a,b=row['a'],row['b']
        pairs=[(x,y)for q in trial.values()for x,y in zip(q[a],q[b])]
        pos=sum(x==0<y for x,y in pairs);neg=sum(y==0<x for x,y in pairs)
        assert (pos,neg)==(int(row['rescue']),int(row['lost']))
        gap=sum(y-x for x,y in pairs)
        near(row['hp'],gap/(519*n),.0001)
        near(row['du'],(gap+48*(pos-neg))/(519*n),.0001)
    return numbers
def cases():
    run=runpy.run_path(str(HOME/'demo.py'),run_name='audit_demo')['run']
    for label in ('EXAMPLE','PILOT'):
        x=read(DOC/(label+'.json'))
        run(x)
        example=copy.deepcopy(x)
        example[0]['expected']['12']['commit']+=1
        assert reject(lambda:run(example))==1
    return True
def main():
    d=locked()
    assert digest(DOC/'LOCK.md')==d['agreement']and digest(OUT/'freeze.json')=='dd33684ca303461c6381e4798bf1863a2a0705dcaa1bd672066f7065f1270761'
    assert not git('diff','--name-only')and not git('diff','--cached','--name-only')
    for f in HOME.glob('*.py'):ast.parse(f.read_bytes(),str(f))
    assert not any(f.is_dir()for f in HOME.iterdir())
    for k,h in get('start.json')['deps'].items():assert digest(H/k)==h
    for k,h in BIND['code'].items():assert digest(parent.HOME/k)==h
    for k,h in d2.get('freeze.json')['code'].items():assert digest(d2.HOME/k)==h
    for section,loc in [('rules','rules'),('src','source')]:
        for k,h in read(H/'b7/inputs.json')[section].items():assert digest(H/loc/k)==h
    for k in ['release1','trace1','judge1','mc1','route1','local1','grid2']:
        folder=OUT/'bin'/k
        obj=read(folder/'pin.json');assert digest(folder/'tree9.exe')==obj['exe']
        for key,h in obj['generated'].items():assert digest(folder/key)==h
    info('launch',now())
    complete=held_check()
    tags=set();notes=Counter()
    for f in sorted((OUT/'price/hp').glob('*.gz')):
        v=read(f);k=v['r'];b=v['trace']['book']
        assert v['seed']==b[1]==seedvalue(k,2)and len(b[2])==768
        assert b[1]not in tags;tags.add(b[1])
        notes['tickets']+=len(b[2])*len(b[2][0])
    assert len(tags)==519
    extra=get('verify/backups.gz')
    for k,h in extra['manifest'].items():assert digest(OUT/'detail/hf'/(k+'.gz'))==h
    assert extra['counters']['modes']==519*18
    repeats=set()
    for i in range(3):
        r=get(f'repeat/release1/part{i}.json')
        for k,a,j,checks in r['records']:
            repeats.add((k,a));notes['rechecked']+=checks
    assert len(repeats)==12*14
    for k in ('hc','rc'):
        notes.update(get(f'repeat/{k}.gz')['counts'])
    info('fresh',now(),notes)
    x=redact_audit();s=prove_sparse()
    info('masked',x,s)
    v=independent_pairs('hc',48)
    q=independent_pairs('rc',36)
    seen=cases()
    provisional={k:(HOME/k).read_text('utf8')for k in d['code']}
    assert all(sha(z.encode('utf8'))==d['code'][k]for k,z in provisional.items())
    if not (OUT/'frozen-source.gz').exists():save('frozen-source.gz',orjson.dumps(provisional))
    else:assert provisional==get('frozen-source.gz')
    export('FREEZE.json',(OUT/'freeze.json').read_bytes())
    rec=dict(at=now(),lock=digest(OUT/'freeze.json'),complete=complete,extra=notes,HC=v,RC=q,tests=extra['tests'],
        ledger=extra['counters'],blind=x,sparse=s,examples=seen,snapshot=digest(OUT/'frozen-source.gz'),
        limits=safety(),prior=HEAD,review='separate cold processes, no model choice rerun in this pass')
    info(now(),v,q,save('audit.json',rec))
if __name__=='__main__':main()
