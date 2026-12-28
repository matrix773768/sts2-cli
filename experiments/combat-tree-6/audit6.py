"""Independent numeric reconstruction from gzip and CSV. No calls to the production aggregator."""
from verify6 import *
import random,math
def raw6(f):return json.loads(gzip.decompress((OUT/f).read_bytes()))
def text6(n):
    with (DOC/(n+'.csv')).open(encoding='utf8',newline='')as f:return list(csv.DictReader(f))
def close(a,b):assert math.isclose(float(a),float(b),rel_tol=1e-10,abs_tol=1e-10),(a,b)
def numeric():
    z=lock()
    roster=raw6('pool.gz');rows=[];s=Counter()
    history=set(q['master']for q in group('test'))
    original=get(PREV/'real/source.gz')['rows'];roles=ro('roles.json')
    denied={original[i]['master']for part in get(B/'val5/plan.gz')['parts']for i in part}
    ban={x['master']for pool in get(H/'roster.gz')['data'].values()for x in pool}
    ban|=denied|{x['master']for kind in ('pilot','native')for x in group(kind)}
    ban|={group('test')[j]['master']for j in z['authority']['blocked']}
    selected={r['master']for r in roster}
    assert not ban&selected and len(selected-history)==35 and len(selected)==128
    assert set(x['entry']for x in roster)<={r['entry']for r in original if r['room']=='Normal'and r['split']==1}
    grid=text6('KEYS')
    for i in range(512):
        q=raw6(f'math/{i}.gz');rows.append(q['games'])
        assert str(q['world'])==grid[i]['world']and q['entry']==grid[i]['entry']and str(q['key'])==grid[i]['key']
        assert [i//4,i%4,q['key'],q['world'],q['entry']]==z['grid'][i]
        for v in q['games'].values():
            c,ok,h,d=v['B'][0]
            assert ok and c==sum(t[3]for t in v['T'])
            s['games']+=1
    for l in text6('LEDGER'):
        i=int(l['pos']);a=l['arm'];b=rows[i][a.split('-')[0]+'-B'];v=rows[i][a]
        for t,k in [(b,'base'),(v,'cost')]:assert t['B'][0][0]==int(l[k])
        assert int(l['saving'])==int(l['base'])-int(l['cost'])
        s['comparisons']+=1
    for l in text6('TIMING'):
        a=l['arm'];vv=[m[a]for m in rows if a in m]
        assert int(l['n'])==len(vv)
        for field in ('wall','cpu','ns'):
            t=sorted(z[field]for z in vv)
            close(l[field+'_ms'],sum(t)/len(t)/1e6)
            close(l[field+'_p95'],t[(95*len(t)-1)//100]/1e6)
            close(l[field+'_max'],max(t)/1e6)
        close(l['paid'],sum(v['B'][0][0]for v in vv)/len(vv))
        close(l['drink'],sum(v['B'][0][3]for v in vv))
    for l in text6('PAIR'):
        a=l['arm'];kind=l['group'];k=0 if l['metric']=='hp'else 3
        arms=['J51-P','J173-P']if a=='S'else ['E-P'if a=='matched'else a]
        vals={}
        for i,r in enumerate(roster):
            if kind!='all'and (r['master']in history)!=(kind=='repeat'):continue
            v=[]
            for g in rows[4*i:4*i+4]:
                for arm in arms:
                    if arm not in g:continue
                    b='E-C'if a=='matched'else arm.split('-')[0]+'-B'
                    v.append(g[b]['B'][0][k]-g[arm]['B'][0][k])
            vals[r['master']]=sum(v)/len(v)
        ys=list(vals.values());n=len(ys)
        assert int(l['N'])==n and int(l['flat'])==ys.count(0)and int(l['plus'])==sum(v>0 for v in ys)
        close(l['mean'],sum(ys)/n)
        skip=max(ys,key=abs);close(l['drop'],(sum(ys)-skip)/(n-1))
        gen=random.Random(62025)
        ci=sorted(sum(ys[int(n*gen.random())]for _ in range(n))/n for _ in range(10000)) if any(ys)else [0]*10000
        close(l['low'],ci[249]);close(l['high'],ci[9749]);s['bootstrap_rows']+=1
    proof={(r['case']):r for r in get('checks/live.json')}
    for line in text6('REPRICE'):
        name=line['arm'];key=line['pos']+'-'+name
        u=raw6('price/'+key+'-'+line['step']+'.gz')
        for idx,d in enumerate(u['z']):
            assert d['n']==len(d['links'])and d['d']==sum(w for k,w in d['links'])
            values=[u['bounds'][i]for i,w in d['links']]
            for field,col in [('l',1),('u',2)]:
                if col==2 and any(x[col]==INF for x in values):
                    assert not line[field+str(idx)];continue
                cost=sum(w*u['bounds'][i][col] for i,w in d['links'])
                assert F(line[field+str(idx)])==d['fee']+F(cost,d['d']*Q)
            s['segments']+=1
        if line['source']=='proof':
            p=proof[key];j=next(j for j in rows[int(line['pos'])][name]['J']if j[4]==1)
            assert F(p['policy'])<=F(j[8],Q)<F(j[5],Q)
            assert F(p['margin'])==F(j[5]-j[8],Q)>0
            s['witnesses']+=1
        s[line['source']+'_'+line['result']]+=1
    for l in text6('REAL'):
        q=raw6('native/'+l['i']+'.gz')['games'];v=q[l['arm']]
        assert sum(max(0,x-y)for seq in v['events']for x,y in seq)==int(l['loss'])
        close(l['ratio'],v['clock']['wall']/q['P']['clock']['wall']);s['native']+=1
    for l in text6('NATIVE'):
        v=[t for t in text6('REAL')if t['arm']==l['arm']]
        assert len(v)==32 and sum(int(x['won'])for x in v)==int(l['won'])
        for a,b in [('paid','loss'),('settled','settled'),('wall_ms','wall_ms'),('cpu_ms','cpu_ms')]:
            close(l[a],sum(float(x[b])for x in v)/32)
        close(l['max_ratio'],max(float(t['ratio'])for t in v))
    print(s);save('checks/numeric.json',dict(count=s,lock=digest(OUT/'lock.json')))
def extended():return policies('COMPLETE','checks/extended.json')
def focus():return policies('FOCUS','checks/focus.json')
def policies(panel='POLICY',record='checks/policy.json'):
    lock();m=Counter();vals=defaultdict(lambda:F());totals=defaultdict(lambda:F())
    with ref()as p:
        for line in text6(panel):
            pos=int(line['pos']);r=get('pool.gz')[pos//4]
            z=raw6(line.get('folder','policy')+'/{}-{}-{}.gz'.format(pos,line['arm'],line['step']))
            rd=Reader(p,r)
            for a,known in zip(z['v'],('base','controller')):
                values={};keys=a['table']
                for node in a['memo']:
                    x,tries=keys[node['i']]
                    if 'proof'in node:
                        result=F(node['proof']['policy'])
                        assert result<=F(node['proof']['U'])<F(node['proof']['L'])
                    else:
                        fee,d,law=rd.segment(tuple(x),node['route'])
                        assert fee==node['cost']and d==node['den']
                        assert law==Counter({tuple(keys[i][0]):w for i,w in node['links']})
                        result=F(fee)
                        for i,w in node['links']:
                            if not won(keys[i][0]):result+=F(w,d)*values[i]
                    assert result==F(node['value']);values[node['i']]=result
                    m['read']+=1
                if a['stop']:assert not line[known];m['incomplete']+=1
                else:assert values[a['root']]==F(line[known]);m['full']+=1
            if line['saved']:
                diff=F(line['base'])-F(line['controller']);assert diff==F(line['saved'])
                if line['source']=='proof':assert diff>0
                vals[line['arm']]+=diff
                m['pairs']+=1
            if line['source']=='proof':
                totals[line['arm']]+=F(next(v['margin']for v in get('checks/live.json')if v['case']==str(pos)+'-'+line['arm']))
    print(m,vals,totals)
    save(record,dict(counts=m,saved={a:str(b)for a,b in vals.items()},strict={a:str(b)for a,b in totals.items()}))
if __name__=='__main__':
    for method in sys.argv[1:]:globals()[method]()
