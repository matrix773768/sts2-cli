"""Light tables from the independently reviewed natural-world records."""
from od_extract import *
from boss_pairs import compare_panel,old_comparison
import io,csv
from statistics import mean,median
from deploy_check import report
L=D/'results'
def prior():
    base=D.with_name('outer-search-1')/'results/comparisons'
    z=old_comparison([load(base/(n+'-pairs.json.gz')) for n in ('main','end')])
    assert z['counts']['net']==104 and z['common']['n']==6434
    assert [round(e,2) for e in z['common']['stats']['bootstrap95_pp']]==[.54,2.16]
    return z
def compact(v):
    return orjson.dumps(v,option=orjson.OPT_SORT_KEYS|orjson.OPT_SERIALIZE_NUMPY)
def archive(p,blob):
    if p.is_file():
        assert p.read_bytes()==blob,p
        return
    p.parent.mkdir(exist_ok=True,parents=True)
    tmp=p.with_name(p.name+'.'+str(time.time_ns())+'.part')
    with tmp.open('xb') as f:
        f.write(blob)
        f.flush()
        os.fsync(f.fileno())
    tmp.rename(p)
def table(rows):
    f=io.StringIO(newline='')
    w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    return f.getvalue().encode()
def frac(a,b):return a/b if b else None
def arm_stats(data):
    allarms=[]
    acts=[]
    fall=[]
    for arm in ARMS:
        z=[v['arms'][arm] for v in data]
        def count(k,field):return sum(q['by_act'].get(str(k),{}).get(field,0) for q in z)
        reasons=Counter()
        for q in z:reasons.update(q['reasons'])
        for name,n in sorted(reasons.items()):
            act,reason=name.split('/')
            fall.append(dict(arm=arm,act=act,reason=reason,menus=n))
        for k in (1,2):
            num=sum(str(k) in v['by_act'] for v in z)
            won=sum(v['clear'+str(k)] for v in z)
            reach=sum(str(k) in v['boss'] for v in z)
            row=dict(arm=arm,act=k,assigned=len(z),exposed=num,arrival=reach,won=won,
                     conditional=frac(won,reach),all_rate=won/len(z))
            for j in ('menus','take','switch','picked','skip','post','post_take','post_switch','rest','smith','smith_menu','drinks'):
                row[j]=count(k,j)
            for j in ('deck','attack','block','draw','relic','pot'):
                row[j]=frac(count(k,j),num)
            for g in ('normal','elite','boss','other'):
                nf=count(k,g)
                hp=count(k,g+'_damage')
                row.update({g:nf,g+'_sum':hp,g+'_per_fight':frac(hp,nf),g+'_per_start':hp/len(z)})
            acts.append(row)
        a,b=acts[-2:]
        q=dict(arm=arm,worlds=len(z),act1=a['won'],reach2=b['arrival'],win2=b['won'],win_rate=b['all_rate'],
               cond2=b['conditional'],cpu_s=sum(v['cost'] for v in z),card_s=sum(v['od'] for v in z),
               worker_s=sum(v['sec'] for v in z),battles=sum(v['battles'] for v in z),
               steps=sum(v['steps'] for v in z),b_verified=sum(v['proof'].get('b_passed',0) for v in z),
               c_verified=sum(v['proof'].get('c_passed',0) for v in z))
        for j in ('menus','take','switch','picked','skip','post','post_take','post_switch'):
            q[j]=a[j]+b[j]
        q.update(take_rate=frac(q['take'],q['menus']),switch_per_menu=frac(q['switch'],q['menus']),
                 switch_per_take=frac(q['switch'],q['take']))
        allarms.append(q)
    return allarms,acts,fall
def first_stats(data):
    out=[]
    for p in PAIRS:
        ds=[v['split'][p] for v in data if v['split'][p] is not None]
        out.append(dict(pair=p,n=len(data),different=len(ds),act1=sum(x[1]==1 for x in ds),
                        act2=sum(x[1]==2 for x in ds),median_step=median(x[0] for x in ds) if ds else None,
                        median_floor=median(x[2] for x in ds) if ds else None))
    return out
def projections(data):
    m=[dict(world=v['seed'],**{a:v['arms'][a]['clear2'] for a in ARMS}) for v in data]
    starts={str(v['world']):[] for v in m}
    scores={str(v['world']):[v[k] for k in ARMS] for v in m}
    samples={k:v for k,v in scores.items() if all(y in (0,1) for y in v)}
    allarms,acts,fall=arm_stats(data)
    bs=[compare_panel(data,p,k) for k in (1,2) for p in BPAIRS]
    one=[]
    material=[]
    for row in bs:
        for name in ('same','diverged','different'):
            g=row[name]
            z=g['stats']
            lo,hi=z.get('bootstrap95_pp',[None,None])
            a=dict(act=row['act'],pair=row['pair'],sample=name,n=g['n'],a=g['a'],b=g['b'],a_rate=frac(g['a'],g['n']),
                   b_rate=frac(g['b'],g['n']),both_win=g['both_win'],both_loss=g['both_loss'],a_only=g['a_only'],b_only=g['b_only'],
                   diff_pp=z.get('diff_pp'),lower=lo,upper=hi,constant=z.get('constant'))
            one.append(a)
            for k,(n,x,y,diff) in g['metrics'].items():
                material.append(dict(act=row['act'],pair=row['pair'],sample=name,field=k,n=n,a=x,b=y,diff=diff))
    summary=dict(arms=allarms,pairs=report(starts,scores),complete6=report(samples,samples),shared=len(samples),
                 split=first_stats(data),boss=bs,prior=prior())
    return {'roster.csv':table([dict(world=v['world']) for v in m]),'results.csv':table(m),
        'arms.csv':table(allarms),'by_act.csv':table(acts),'first.csv':table(summary['split']),
        'coverage.csv':table(fall),'boss_pairs.csv':table(one),'boss_resources.csv':table(material),
        'boss_arrival.csv':table([dict(act=x['act'],pair=x['pair'],**x['progress']) for x in bs]),
        'summary.json':compact(summary)+b'\n'}
def reviewed():
    lock=load(Y/'lock.json')
    record=load(Y/'confirm.json')
    blocks=[]
    stamps=[]
    data=[]
    folder=Y/'runs'/record['log']
    for p in sorted(folder.glob('[0-9]*.json')):
        q=load(p)
        blocks.extend(q['rows'])
        stamps.append(q['stamp'])
        r=load(Y/'checks'/(digest(p)+'.json'))
        assert r['source']==digest(p) and r['script']==digest(D/'od_extract.py')
        data.extend(r['worlds'])
    assert record['times']==stamps and record['rows']==blocks
    assert len(data)==512 and [v['seed'] for v in data]==lock['seeds']
    assert len(blocks)==3072 and len(set((s,k) for s,k,*_ in blocks))==3072
    return data
def publish():
    check()
    data=reviewed()
    for lo in range(0,512,128):
        archive(L/f'rows-{lo//128}.json.gz',gzip.compress(compact(data[lo:lo+128]),mtime=0))
    for name,v in projections(data).items():archive(L/name,v)
    items=load(Y/'reservation.json')
    archive(L/'exclude.csv',table([dict(role=k,**v) for k,ids in items['roles'].items() for v in items['reserved'] if v['seed'] in ids]))
    for n in ('lock','cold','stop-after-deploy'):
        archive(L/(n+'.json'),compact(load(Y/(n+'.json')))+b'\n')
    print('published',len(data),digest(L/'summary.json'))
if __name__=='__main__':publish()
