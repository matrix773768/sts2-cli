"""Extra coverage checks: physical masks, conditioning, origins and actual network influence."""
from reader121 import *
def query_traffic():
    data={};ops=set()
    for p in (W/'wire/chain').glob('*'):
        ordinary=read(p/'ordinary.gz')
        i=ordinary['row'];raw=ordinary['capture'];certs={}
        for label,v in read(p/'bounded.gz').items():
            path=p/f'bounded{label}.gz'
            if not path.exists():path=p/f'{label}.gz'
            u=read(path);idx=int(label);pred=u['capture']
            assert 0<=pred['new'][i][idx][0]<=1
            for field in ('old','query','x','public','f','g'):assert raw[field]==pred[field]
            assert pred['query'][i][idx][2]==1
            for field in ('new','bound','z','mu'):assert raw[field][i]!=pred[field][i]
            assert raw['new'][i][:idx]+raw['new'][i][idx+1:]==pred['new'][i][:idx]+pred['new'][i][idx+1:]
            first=ordinary['p']['trace'][0]['f6'];next_=u['p']['trace'][0]['f6']
            assert first['commit']==next_['commit'] and first['result7']['steps'][0]['values']!=next_['result7']['steps'][0]['values']
            assert first['result7']['focus']==next_['result7']['focus']
            ops.add(v['q']['op'])
            certs[label]=[v['q']['task'],v['q']['op'],v['hp'],first['pick']]
        assert len(certs)==35 and set(x[0]for x in certs.values())=={'R1','R2','R3','R4','Q5','Q6'}
        broken=read(p/'cut.gz')
        assert broken['off']['capture']['new']!=broken['change']['capture']['new']
        assert broken['off']['capture']['mu']==broken['change']['capture']['mu']
        for file in p.glob('hidden*'):
            other=read(file)
            assert ordinary['p']['tape']!=other['p']['tape']
            assert ordinary['key']==other['key']and raw==other['capture']
            r,t=[x['p']['trace'][0]['f6']for x in (ordinary,other)]
            assert r['result7']['focus']==t['result7']['focus']and r['commit']==t['commit']
            for a,b in zip(r['result7']['steps'],t['result7']['steps'],strict=True):
                assert a['job']==b['job'] and a['values']==b['values']
        data[p.name]=certs
    assert len(data)>=2
    for n in [120,121,122]:
        exposures=read(V/f'learn/exposure{n}.gz')
        assert ops<=exposures['op'].keys()
    return data
def panels():
    d={};seen=defaultdict(set)
    for g in ('train','dev'):
        path=V/f'tensors/{g}/time'
        keys=read(path/'keys.gz');q=read(path/'queries.gz');y=np.load(path/'y.npy')
        used=defaultdict(set);tasks=defaultdict(set)
        sel=sorted(set(v for r in read(V/'models/M120/train.gz')['steps']for v in r['req']['time']))if g=='train'else list(range(len(keys)))
        for i in sel:
            k=keys[i]
            for j,o in enumerate(q[i]):
                if y[i,j,0]>0:used[o['op']].add((k[0],k[4]))
                if k[5]!='rows'or o['phase']!='D'or o['window']!=2:continue
                if o['op']=='afterDown'and o['target']<o['other'] or o['op']=='stock'and o['subject']=='Strength':
                    tasks[o['task']].add((k[2],k[3],y[i,j,0]>0))
            seen[k[2]].add(g)
        counts={q0:[len(s),len({x[1]for x in s}),sum(int(x[2])for x in s)]for q0,s in tasks.items()}
        print(g,counts,{k:len(v)for k,v in used.items()},flush=True)
        for typ in ('Q5','Q6'):
            n,dn,pos=counts[typ]
            if g=='train':assert n>=64
            else:assert n>=24 and dn>=4 and min(pos,n-pos)>=6
        d[g]=dict(primary=counts,ids={a:sorted(v)for a,v in used.items()})
        for k in ['returning','entry','launch','expiry','used','growth','available','joint']:assert len(used[k])>=2
    assert all(len(v)==1 for v in seen.values())
    return d
def strict():
    proof=read(W/'frozen/strict.gz')['rows'];states=set();inventory=set()
    with closing(Probe('pr3'))as pr:
        for s in proof:
            k=s['id'];tag=s['root'];i=s['slot']
            frozen=read(W/f'double/{tag}.gz');r=frozen['r']
            source=read(W/f"paid/{frozen['origin']}/{tag}.gz")
            z=frozen['cells'][i];b=source['sides'][i//2]
            start=r['prefix']+b['side'];cut=start+z['first']['tape']
            mass=n=0;ref=s['contract'];states.add(ref['state']);inventory.add(tuple(s['inventory']))
            assert hashlib.sha256(orjson.dumps(z['deck'],option=orjson.OPT_SORT_KEYS)).hexdigest()==ref['state']
            for key,p,y,uid in s['proof']:
                x=pr(k,cut,depth=3,fork=[r['step'],b['key']],fork2=[len(start),key])
                assert sig(x)==uid and not x['unresolved']
                nodes=x['nodes'];t=next(j for j,e in enumerate(nodes[0]['b']['enemies'])if alive(e))
                hp=nodes[0]['b']['enemies'][t]['hp']
                paths=[]
                for j,node in enumerate(nodes):
                    st=node.get('b')
                    if not st or st['choice']or st['block']<5 or hp-st['enemies'][t]['hp']<6:continue
                    tape=[]
                    while j:
                        tape.insert(0,nodes[j]['a']);j=nodes[j]['p']
                    paths.append(tape)
                assert paths==y
                mass+=p*bool(paths);n+=p
            assert n==s['den'] and abs(mass/n-s['gold'])<1.e-12 and abs(mass/n-s['price']-s['residual'])<1.e-12
    assert len(states)>=8 and len(inventory)>=2
    return [len(states),len(inventory)]
def check_support():
    allrows={};coverage=Counter();out=Counter()
    for g in ('train','dev','replicate'):
        cases={}
        for p in sorted((V/f'labels/{g}').glob('*')):
            t=read(p);r=t['r'];den=len(t['rows']);unit={'R1':30,'R2':20,'R3':30,'R4':20}[r['task']]
            stats=[];diff=[]
            for row in t['rows']:
                diff.append([])
                for item in row['sides']:
                    a=item['answer'];out[g+' '+r['task']+' '+a['status']]+=1
                    if a['hit']is None:diff[-1].append([float('nan')]*3)
                    elif a['hit']:diff[-1].append([1,a['value'],a['value']**2])
                    else:diff[-1].append([0]*3)
            arr=np.array(diff);bounds=[]
            for j in (0,1):
                missed=np.isnan(arr[:,j,0]).mean()
                low=np.nansum(arr[:,j],axis=0)/den
                assert abs(t['est']['missing'][j]-missed)<1.e-9
                upper=low.tolist()if not missed else [low[0]+missed,'unbounded','unbounded']
                bounds.append([low,upper])
            if not np.isnan(arr).any():
                x=arr[:,0]-arr[:,1]
                band=np.maximum(x.std(0,ddof=1)*1.5/math.sqrt(den),[.01,.01*unit,.01*unit**2])
                status=np.where(abs(x.mean(0))>band,np.sign(x.mean(0)),0)
                cases[r['root']]=[r['task'],bounds,band,status]
            else:cases[r['root']]=[r['task'],bounds,None,None]
        allrows[g]=cases
    checked=[]
    for root,(task,bounds,band,d)in allrows['replicate'].items():
        same=allrows['dev'][root][3]*d
        if max(same)>0:
            checked.append([root,task,same]);coverage[task]+=1
    assert len(checked)>=12 and len(coverage)>=3
    print('confirmed',coverage,len(checked),sum(int(min(y[2][1:])>0)for y in checked),flush=True)
    return dict(bounds=allrows,confirmed=checked,coverage=coverage,status=out)
if __name__=='__main__':
    guard();data=panels();wire=query_traffic();print('pricing',len(wire),flush=True)
    bounds=check_support();tests=strict();print('strict',tests)
    save(V/'audit/coverage.gz',dict(questions=data,intervention=wire,label=bounds,strict=tests))
