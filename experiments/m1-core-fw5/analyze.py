from run import *
import csv, hashlib, zipfile
from collections import Counter

def read(p):
    with gzip.open(p,'rt') as f:return json.load(f)
def dump_csv(name,rows):
    with (HERE/name).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
def learning():
    full={};curves=[];metrics=[]
    for arm in ('A','B'):
        out=HERE/arm
        end=json.loads((out/'endpoint.json').read_text())
        keys=['n','valid','attempted','victories','outside','real_normal','skipped','potions']
        tasks={t:Counter() for t in ('A','C')}
        def curve(rec,d):
            curves.append(dict(arm=arm,seconds=rec['elapsed'],decisions=rec['total'],update=rec['update'],
                wins=d['victories'],act2=d['reaches'][0],act3=d['reaches'][1],mean_floor=d['mean_floor'],
                **{f'stage{i+1}_{key}':x[j] for i,x in enumerate(d['stages']) for j,key in enumerate(['seen','pass'])},
                unresolved=sum(n for k,n in d['status'].items() if k not in VALID)))
        curve(dict(update=0,total=0,elapsed=0.),json.loads((out/'dev-initial.json').read_text()))
        stats=[]
        with zipfile.ZipFile(out/'training.zip','w') as z:
            for i in range(1,end['update']+1):
                p=out/f'u{i:05d}.gz';rec=read(p);z.write(p,p.name)
                assert rec['update']==i
                if rec['dev']:curve(rec,rec['dev'])
                assert all(math.isfinite(v) for v in rec['ppo'].values())
                met=dict(arm=arm,update=i,seconds=rec['elapsed'],decisions=rec['total'],**rec['ppo'])
                metrics.append(met);stats.append(rec['ppo'])
                for task,r in rec['tasks'].items():
                    s=tasks[task]
                    s.update({k:r[k] for k in keys})
                    s.update({'surrogate_'+k:v for k,v in r.get('surrogate_resource_totals',{}).items()})
                    for j,(seen,passed) in enumerate(r['stages'],1):
                        s[f'seen{j}']+=seen;s[f'pass{j}']+=passed
                    reward=r['reward']
                    if r['valid']==0:reward=[0.]*5
                    assert len(reward)==5
                    for j,h in enumerate(reward):s[f'reward{j}']+=h
                    for j,h in enumerate(r['boss_steps'],1):s[f'boss_steps{j}']+=h
                    for k,v in r['status'].items():s[k]+=v
                if arm=='B':assert rec['tasks']['C']['n']==9*rec['tasks']['A']['n']
        if curves[-1]['update']!=end['update']:
            final_dev=json.loads((out/'dev-final.json').read_text())['latest']['metrics']
            curve(end,final_dev)
        assert sum(s['valid'] for s in tasks.values())==end['total']
        assert sum(s['n'] for s in tasks.values())==end['attempts']
        models=[]
        for p in sorted(out.glob('*.pt')):
            cp=torch.load(p,map_location='cpu',weights_only=False)
            assert cp['exe']==digest(ENGINE) and cp['state']['arm']==arm
            models.append(dict(file=p.name,sha256=digest(p),decisions=cp['state']['total'],update=cp['state']['update']))
        avg={k:float(np.mean([s[k] for s in stats])) for k in stats[0]}
        full[arm]=dict(end=end,tasks=tasks,models=models,avg_ppo=avg,first_ppo=stats[0],last_ppo=stats[-1])
    matched=[]
    cap=min(l['end']['total'] for l in full.values())
    for target in range(700000,cap+1,700000):
        for a in ('A','B'):
            r=next(x for x in curves if x['arm']==a and x['decisions']>=target)
            assert r['decisions']-target<16000
            matched.append(dict(target=target,**r))
    dump_csv('matched-decisions.csv',matched)
    dump_csv('development.csv',curves);dump_csv('ppo.csv',metrics)
    return full

def independent():
    res={}
    for mode in ('greedy','stochastic'):
        groups={}
        for arm in ('initial','A','B'):
            rows=read(HERE/f'{arm}-{mode}.json.gz')
            assert all(r['task']=='A' and not r['prefix_len'] and not r['skips'] for r in rows)
            assert all((r['status']=='Victory')==(4 in r['boss_pass']) for r in rows)
            def vector(r):
                return [r['status']=='Victory',r['act']>=2,r['act']>=3,3 in r['boss_pass'],4 in r['boss_seen'],r['floor']]
            groups[arm]=([r['seed'] for r in rows],np.array(list(map(vector,rows)),float))
            choices=Counter(p.split(' {')[0] for r in rows for p in r['rest'])
            res[f'{arm}-{mode}']=dict(**summarize(rows),rest_menu_actions=choices,
                end_deck_mean=np.mean([len(r['end']['deck']) for r in rows]),end_gold_mean=np.mean([r['end']['gold'] for r in rows]),
                end_relic_mean=np.mean([len(r['end']['relics']) for r in rows]),
                elite_encounters=sum(root[3]=='Elite' for r in rows for root in r['roots']),
                combat_encounters=sum(len(r['roots']) for r in rows))
        for a,b in [('initial','A'),('initial','B'),('A','B')]:
            assert groups[a][0]==groups[b][0]
            dif=groups[b][1]-groups[a][1];rng=np.random.default_rng(20261130)
            boot=np.concatenate([dif[rng.integers(len(dif),size=(100,len(dif)))].mean(1) for _ in range(30)])
            ci=np.quantile(boot,[.025,.975],axis=0).T
            for j in range(5):
                if np.all(dif[:,j]==0):
                    bound=1-.05**(1/len(dif));ci[j]=[-bound,bound]
            res[f'{mode}-{b}-minus-{a}']={k:[v,*c] for k,v,c in zip(['full_win','act2','act3','third_boss_pass','fourth_boss_seen','floor'],dif.mean(0),ci)}
    return res
if __name__=='__main__':
    write(HERE/'ledger.json',learning());write(HERE/'confirmation.json',independent())
