"""A separate raw reader for commitments, cold executions and native HP writes."""
from reader121 import *
def payments(x):
    assert len(x['trail'])>0
    hp=x['trail'][0]['b']['hp'];paid=heal=0
    for step in x['trail']:
        assert hp==step['b']['hp']
        for atom in flatten_frame(step):
            if atom[0]!='rep9d_hp':continue
            assert hp==atom[1]
            paid+=max(0,hp-atom[2]);heal+=max(0,atom[2]-hp)
            hp=atom[2]
    assert hp==x['end']
    return paid,heal
def recheck(pr,k,s,fork=None):
    tape=s['tape'];x=pr(k,tape,trace=True,fork=fork)
    assert 'error'not in x and x['end']==s['hp']and len(x['trail'])==len(tape),(k,fork,x.get('error'),x.get('end'),s['hp'])
    for a,z in zip(tape,x['trail']):
        assert 0<=a<len(z['m'])and z['masked']!=a and z['a']==a
    l,g=payments(x)
    return [sig(x),l,g,sum(len(s['cuts'])for s in x['trail']),sum(bool(s['b']['choice'])for s in x['trail'])]
def fights():
    guard();counts=Counter();proofs=[];pairs=[]
    with closing(Probe('pr4'))as pr:
        for p in sorted((W/'fights/first').glob('*')):
            a=read(p);b=read(W/'fights/cold'/p.name)
            assert a['r']==b['r'];k=a['r']['id']
            counts[a['r']['cell']]+=1
            for arm in ('Plan','F','M'):
                s,t=a['arms'][arm],b['arms'][arm]
                for f in ('tape','win','hp','stats','records'):assert s[f]==t[f],(k,arm,f)
                proof=recheck(pr,k,s)
                counts.update(actions=len(s['tape']),pending=proof[-1],games=1)
                reasons=Counter()
                for r,u in zip(s['trace'],t['trace'],strict=True):
                    assert r['step']==u['step']
                    if 'result7'not in r['f6']:
                        assert 'result7' not in u['f6'] and r['f6']['commit']==u['f6']['commit'] and r['f6']['outcome']==u['f6']['outcome']
                        reasons[r['f6']['outcome']]+=1;continue
                    v,w=r['f6'],u['f6']
                    assert v['commit']==w['commit']==s['tape'][r['step']:r['step']+len(v['commit'])]
                    if 'reason'not in v['result7']:
                        assert v['result7']==w['result7']==dict(pick=0,steps=[])and v['offers']==1
                        reasons['incumbent']+=1;continue
                    if v['result7']['reason']=='win':
                        assert v['result7']==w['result7']
                        reasons['win']+=1;continue
                    assert v['result7']['focus']==w['result7']['focus']
                    for d,e in zip(v['result7']['steps'],w['result7']['steps'],strict=True):
                        assert all(i==j or abs(i-j)<=.0002 for i,j in zip(d['values'],e['values'],strict=True))
                    reasons[v['result7']['reason']]+=1
                proofs.append([k,arm,s['hp'],s['seconds'],t['seconds'],reasons,proof,s['models']])
            pairs.append([k,*[a['arms'][arm]['hp']for arm in ('Plan','F','M')]])
    assert all(counts[c]==2 for c in CELLS)
    print(counts,pairs,flush=True)
    save(V/'audit/battles.gz',dict(proof=proofs,hp=pairs,stats=counts))
def tickets():
    guard();t0=time.monotonic()
    cfg=read(W/'confirm.json');lock=read(W/'choices.json')
    assert lock['tickets']==digest(W/'rosters/accept.gz')
    jobs={r['root']:r for r in read(W/'rosters/accept.gz')}
    train=read(V/'audit/split.gz')['registries'];used=set();sums=[];proofs={};counts=Counter()
    with closing(Probe('pr4'))as pr:
        for no,r,t in read(old.H/'fixed.gz'):
            if no not in cfg['subset']:continue
            k=t['root'];data=read(W/f'decisions/{k}.gz');job=jobs[k]
            v=read(W/f'tickets/accept/{k}.gz')
            assert v['r']==job and r['donor']==job['donor']and t['prefix']==job['prefix']
            actions={}
            for a,d in data['arms'].items():
                leaf=d['trace']['f6']
                word=t['words'][leaf['result7']['pick']]
                assert leaf['commit']==word==job['actions'][job['arms'][a]]
                actions[a]=tuple(word)
            assert set(actions.values())==set(map(tuple,job['actions']))
            columns=defaultdict(dict);proofs[k]=[]
            assert len(v['rows'])==16*len(set(actions.values()))
            for s in v['rows']:
                side,key=s['side'],s['key'];word=job['actions'][side]
                assert str(key)not in train and (key,tuple(word)) not in used
                used.add((key,tuple(word)))
                assert s['tape'][:len(t['prefix'])+len(word)]==t['prefix']+word
                p=recheck(pr,r['id'],s,[t['step'],key]);proofs[k].append([key,side,*p])
                counts.update(tickets=1,actions=len(s['tape']),gross=p[1],received=p[2],pending=p[-1],cuts=p[-2])
                columns[tuple(word)][key]=s['hp']
            exp=set(range(cfg['salt']+no*10000,cfg['salt']+no*10000+16))
            assert all(set(z)==exp for z in columns.values())
            sums.append([k,r['donor'],{a:sum(columns[w].values())/16 for a,w in actions.items()}])
            guard(False)
    assert len(sums)==len(jobs)==32
    v=read(W/'results/tickets.gz')
    for k,d,prices in sums:
        row,=[x for x in v['roots']if x['root']==k]
        assert prices==row['hp']and d==row['donor']
    for name,out in v['pairs'].items():
        a,b=name.split('-')
        dif=[vals[a]-vals[b]for k,d,vals in sums]
        assert sum(dif)/32==out['ci'][2]and sum(d>0 for d in dif)==out['pnz'][0]
        ds=sorted({d for _,d,_ in sums})
        yes={d:[x for x,(_,dd,_)in zip(dif,sums)if d==dd]for d in ds}
        draw=np.random.Generator(np.random.PCG64(121)).integers(0,len(ds),size=(10000,len(ds)))
        agg=np.array([sum(yes[d])for d in ds]);n=np.array([len(yes[d])for d in ds])
        stat=agg[draw].sum(1)/n[draw].sum(1)
        assert np.allclose(np.percentile(stat,[2.5,97.5]),out['ci'][3:5],rtol=0,atol=1.e-10)
    print(counts,round(time.monotonic()-t0,2))
    save(V/'audit/tickets.gz',dict(proof=proofs,stats=counts,primary=sums,seconds=time.monotonic()-t0))
if __name__=='__main__':globals()[sys.argv[1]]()
