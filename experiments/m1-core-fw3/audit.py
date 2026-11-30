"""Reconcile committed rollout/optimizer ledgers and seal the original training products."""
import csv
import gzip
import json
import random
import shutil
import statistics as stats
import zipfile
from collections import Counter
from pathlib import Path

from confirm import BASE, ENGINE, FW2, HERE, NIGHT, SCRATCH, Policy, digest, torch, write
from train import summary

TASKS = 'ABC'
VALID = {'Death','Victory','BattleVictory'}
METRICS = ['value_mse','entropy','approx_kl','grad_norm','parity','loss']
HISTORY = NIGHT.parent / 'outside-fixed'


def csvfile(name, rows):
    with (HERE / name).open('w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def combine(task, batch):
    rows = [u['tasks'][task] for u in batch]
    n = sum(r['n'] for r in rows)
    status, calls = Counter(), Counter()
    for r in rows:
        status.update(r['status'])
        calls.update(r['policy_calls'])
    return dict(n=n, status=dict(status), policy_calls=dict(calls),
                reach=[sum(r['reach'][i] for r in rows) for i in range(3)],
                bosses=[[sum(r['bosses'][i][j] for r in rows) for j in (0,1)] for i in range(3)],
                mean_floor=sum(r['mean_floor']*r['n'] for r in rows if r['n'])/n)


def flat(update, total, r):
    n = r['n']
    s = r['status']
    victory, death, trunc = [s.get(k,0) for k in ('Victory','Death','Truncated')]
    result = dict(update=update,total=total,n=n,wins=victory,win_rate=victory/n,
                  act2=r['reach'][1]/n,act3=r['reach'][2]/n,mean_floor=r['mean_floor'],
                  death=death/n,truncated=trunc/n,other=(n-victory-death-trunc)/n)
    for i,(seen,passed) in enumerate(r['bosses'],1):
        result.update({f'boss{i}_seen':seen,f'boss{i}_passed':passed,f'boss{i}_rate':passed/seen if seen else None})
    return result


def inventory(path):
    cp = torch.load(path, weights_only=False, map_location='cpu')
    s = cp['state']
    assert cp['exe']==digest(ENGINE)
    if path==BASE:
        rec=json.loads((FW2/'evidence/recommendation.json').read_bytes())
        assert rec['arm']=='B' and digest(path)==rec['sha']
    else:
        assert s['fixed_gae']=='outside'
    model = Policy()
    model.load_state_dict(cp['model'], strict=True)
    opt = torch.optim.Adam(model.parameters())
    opt.load_state_dict(cp['optimizer'])
    moments = []
    for param, state in opt.state.items():
        moments.append(int(state['step']))
        for k in ('exp_avg','exp_avg_sq'):
            assert state[k].shape==param.shape and torch.isfinite(state[k]).all()
        assert torch.isfinite(param).all()
    assert len(moments)==len(list(model.parameters())) and min(moments)>0
    torch.Generator().set_state(cp['torch'])
    random.Random().setstate(cp['random'])
    model.export(SCRATCH/'check.f32')
    assert digest(SCRATCH/'check.f32')==s['evals'][-1]['weights']
    pool=s['roots']
    assert all(len(r)==5 and isinstance(r[1],list) for r in pool)
    return s,dict(file=path.name,sha=digest(path),bytes=path.stat().st_size,update=s['update'],
        total=s['total'], counts=s['counts'],weights=s['evals'][-1]['weights'],exe=cp['exe'],
        cost=s['cost'],train_s=s['train_s'],worker_s=s['worker_s'],pool=len(pool),
        pool_worlds=len({r[0] for r in pool}),pool_act=dict(Counter(r[3] for r in pool)),
        pool_room=dict(Counter(r[4] for r in pool)),next_seed=s['next_seed'],avg=s['avg'],
        optimizer_step=moments,lr=opt.param_groups[0]['lr'],
        n_params=sum(p.numel() for p in model.parameters()),rng_bytes=len(cp['torch']),
        deploy_sha=digest(SCRATCH/'check.f32'),eval_count=len(s['evals']))


def main():
    torch.set_num_threads(1)
    SCRATCH.mkdir(exist_ok=True)
    paths=[BASE,NIGHT/'decisions-10000000.pt',NIGHT/'decisions-20000000.pt',NIGHT/'latest.pt']
    states, snapshots = zip(*(inventory(p) for p in paths))
    origin, final=states[0],states[-1]
    start,end=origin['update'],final['update']
    curve,evs=final['curve'],final['evals']
    assert len(curve)==end and [u['update'] for u in curve]==list(range(1,end+1))
    assert curve[:start]==origin['curve'] and evs[:len(origin['evals'])]==origin['evals']
    assert all(s['curve']==curve[:s['update']] for s in states)
    assert all(s['evals']==evs[:len(s['evals'])] for s in states)
    assert json.loads((NIGHT/'curve.json').read_bytes())==json.loads(json.dumps(curve))
    assert json.loads((NIGHT/'evals.json').read_bytes())==json.loads(json.dumps(evs))
    assert json.loads((NIGHT/'origin.json').read_text())==dict(arm='B',origin=digest(BASE))
    assert json.loads((NIGHT/'wins.json').read_bytes())==final['wins']
    logfile=(NIGHT/'night.log').read_text().splitlines()
    logged=json.loads(logfile[-1])
    assert all(final[k]==v for k,v in logged.items())
    prev=origin['counts']
    worlds=set()
    rows_by_update={}
    trunc_phases=Counter()
    # Original committed compressed shards kept in two directly indexable containers.
    with zipfile.ZipFile(HERE/'night-visits.zip','w') as z:
        for u in curve[start:]:
            step=u['update']
            assert [u[k] for k in ('progress_scale','auxiliary_loss_weight','room_floor_reward','preliminary_boss_reward')]==[1.,.4,.002,.05]
            p=NIGHT/f'visits-{step:06}.gz'
            z.write(p,p.name)
            visits=json.loads(gzip.decompress(p.read_bytes()))
            actual=Counter()
            for t in TASKS:
                group=[r for r in visits if r[2]==t]
                assert Counter(r[4] for r in group)==u['tasks'][t]['status']
                actual[t]=sum(r[5] for r in group if r[4] in VALID)
            for seed,_,t,prefix,status,n in visits:
                if t=='A':
                    assert prefix==0 and seed not in worlds
                    worlds.add(seed)
            assert all(u['counts'][t]-prev[t]==actual[t] for t in TASKS)
            assert sum(u['counts'].values())==u['total']
            prev=u['counts']
            rows_by_update[step]=dict(attempts=len(visits),raw=sum(r[5] for r in visits),
                valid=sum(actual.values()),trunc=sum(r[4]=='Truncated' for r in visits))
    assert sorted(worlds)==list(range(origin['next_seed'],final['next_seed']))
    devrows=[]
    selected_dev={}
    with zipfile.ZipFile(HERE/'night-dev.zip','w') as z:
        for e in evs:
            devrows.append(flat(e['update'],e['decisions'],e))
            if e['update']<start:continue
            p=(NIGHT if e['update']>start else HISTORY)/f"dev-{e['update']}.gz"
            group=json.loads(gzip.decompress(p.read_bytes()))
            assert [r['seed'] for r in group]==list(range(53000000,53000096))
            assert all(e[k]==v or (k=='bosses' and e[k]==list(map(list,v))) for k,v in summary(group).items())
            if e['update']>start:
                z.write(p,p.name)
                trunc_phases.update(r['end']['phase'] for r in group if r['status']=='Truncated')
            if e['update'] in {s['update'] for s in states}:
                cards=Counter(c['kind'] for r in group for c in r['end']['deck'])
                selected_dev[e['update']]=dict(status=e['status'],reach=e['reach'],bosses=e['bosses'],
                    resources=e['end_resource_means'],floor=e['mean_floor'],calls=e['policy_calls'],
                    upgraded_mean=sum(c['level']>0 for r in group for c in r['end']['deck'])/len(group),
                    common_extra_cards=cards.most_common(15),trunc_phases=dict(Counter(r['end']['phase'] for r in group if r['status']=='Truncated')),
                    death_act=dict(Counter(r['act'] for r in group if r['status']=='Death')))
    csvfile('fixed-dev.csv',devrows)
    bins=[]
    for e0,e1 in zip(evs,evs[1:]):
        batch=curve[e0['update']:e1['update']]
        bins.append(flat(e1['update'],e1['decisions'],combine('A',batch)))
    csvfile('train-A.csv',bins)
    ledgers=[]
    milestones=[(s['update'],s['total'],s['cost']) for s in states]
    points={a:(b,c) for a,b,c in milestones}
    for line in logfile[:-1]:
        parts=line.split()
        if len(parts)==3 and parts[0].isdigit():
            points[int(parts[0])]=(int(parts[1]),float(parts[2]))
    for a,b in zip(sorted(points), sorted(points)[1:]):
        if a<start:continue
        total0,t0=points[a];total1,t1=points[b]
        w=t1-t0
        raw=sum(rows_by_update[i]['raw'] for i in range(a+1,b+1))
        body=sum(u['wall'] for u in curve[a:b])
        ledgers.append(dict(from_update=a,to_update=b,total=total1,effective=total1-total0,
            actions=raw,wall_s=w,effective_per_s=(total1-total0)/w,actions_per_s=raw/w,
            body_s=body,outside_body_s=w-body))
    csvfile('throughput.csv',ledgers)
    stages=[]
    for a,b in zip(states,states[1:]):
        batch=curve[a['update']:b['update']]
        total=b['total']-a['total']
        raw=sum(rows_by_update[u['update']]['raw'] for u in batch)
        body=sum(u['wall'] for u in batch)
        wall=b['cost']-a['cost']
        sub=dict(updates=[a['update'],b['update']],total=total,raw=raw,body=body,wall=wall,
            residual_s=wall-body,worker_s=b['worker_s']-a['worker_s'],ppo_s=b['train_s']-a['train_s'],
            metrics={k:stats.mean(u[k] for u in batch) for k in METRICS},
            counts={t:b['counts'][t]-a['counts'][t] for t in TASKS},tasks={t:combine(t,batch) for t in TASKS})
        stages.append(sub)
    win=final['wins']['train-sampled']
    wins_by_period={k:sum(u['tasks']['A']['status'].get('Victory',0) for u in series)
                    for k,series in [('inherited',curve[:start]),('night',curve[start:]),('all',curve)]}
    first_batch=json.loads(gzip.decompress((HISTORY/f"visits-{win['update']+1:06}.gz").read_bytes()))
    assert any(r[0]==win['seed'] and r[2]=='A' and r[4]=='Victory' for r in first_batch)
    assert not any(u['tasks']['A']['status'].get('Victory',0) for u in curve[:win['update']])
    for p in paths[1:]:
        out=HERE/p.name
        shutil.copyfile(p,out)
        assert digest(out)==digest(p)
    shutil.copyfile(NIGHT/'night.log',HERE/'night.log')
    write('ledger.json',dict(checkpoints=snapshots,stages=stages,dev_checkpoints=selected_dev,
        night_truncated_dev_phases=trunc_phases,train_A_wins=wins_by_period,first_train_win=win,
        full_attempts={t:combine(t,curve[start:]) for t in TASKS},unique_new_worlds=len(worlds),
        inherited_evals=len(origin['evals']),night_evals=len(evs)-len(origin['evals']),
        dev_evaluations=len(evs),max_night_parity=max(u['parity'] for u in curve[start:]),
        archive_sha={n:digest(HERE/n) for n in ['night-dev.zip','night-visits.zip','night.log']},
        nightly_run_origin=json.loads((NIGHT/'origin.json').read_text())))


if __name__=='__main__':
    main()
