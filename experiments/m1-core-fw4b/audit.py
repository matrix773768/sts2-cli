"""Reconcile committed batches, verify full resume states and measure serialization offline."""
import csv
import io
import math
import random
import shutil
import statistics
import time
import zipfile
from collections import Counter
from confirm import HERE,RUN,MODELS,BIN,Policy,digest,torch,read,save
import json

VALID={'Death','Victory','BattleVictory'}


def write_csv(name, rows):
    with (HERE/name).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)


def tally(batch,t):
    n=raw=effective=0
    status,calls,kept,ends=Counter(),Counter(),Counter(),Counter()
    reach=[0]*3
    bosses=[[0,0] for _ in range(3)]
    for r in batch:
        m=r['tasks'][t]
        vs=[v for v in r['visits'] if v[2]==t]
        assert Counter(v[4] for v in vs)==m['status']
        assert len(vs)==m['n']
        raw+=sum(v[5] for v in vs);effective+=sum(v[5] for v in vs if v[4] in VALID)
        n+=m['n'];status.update(m['status']);calls.update(m['calls']);kept.update(m['kept'])
        ends.update({(p,s):k for p,s,k in m['terminal_by_phase']})
        for i in range(3):
            reach[i]+=m['reach'][i]
            for j in (0,1):bosses[i][j]+=m['bosses'][i][j]
    assert sum(kept.values())==effective and sum(ends.values())==n
    return dict(n=n,raw=raw,effective=effective,status=status,calls=calls,kept=kept,reach=reach,bosses=bosses,
                end_phase=[[p,s,k] for (p,s),k in sorted(ends.items())])


def row(u,total,kind,m):
    s=m['status']; n=m['n']; tr=s.get('Truncated',0);loop=s.get('PolicyNavigationLoop',0)
    death=s.get('Death',0);win=s.get('Victory',0)
    d=dict(update=u,total=total,source=kind,n=n,wins=win,win=win/n,
           act1=m['reach'][0]/n,act2=m['reach'][1]/n,act3=m['reach'][2]/n,floor=m['mean_floor'],
           death=death/n,trunc=tr/n,loop=loop/n,unresolved=(n-win-death-tr-loop)/n,
           abnormal=(n-win-death)/n)
    for i,(seen,passed) in enumerate(m['bosses'],1):
        d.update({f'boss{i}_seen':seen,f'boss{i}_passed':passed,f'boss{i}':passed/seen if seen else None})
    return d


def main():
    inv=json.loads((HERE/'selection.json').read_bytes())['inventory']
    src=MODELS['20M']
    states={}
    for p in [src,*sorted(RUN.glob('*.pt'))]:
        cp=torch.load(p,map_location='cpu',weights_only=False)
        s=cp['state'];u=s['update'];meta=inv[p.name]
        assert meta['sha']==digest(p)
        net=Policy();net.load_state_dict(cp['model'])
        opt=torch.optim.Adam(net.parameters())
        opt.load_state_dict(cp['optimizer'])
        for par,m in opt.state.items():
            assert all(m[k].shape==par.shape and torch.isfinite(m[k]).all() for k in ('exp_avg','exp_avg_sq'))
        assert len(opt.state)==len(list(net.parameters()))
        torch.Generator().set_state(cp['torch']);random.Random().setstate(cp['random'])
        if p!=src:
            assert cp['exe']==digest(BIN) and cp['contract']=='fw4a-v1' and s['fixed_gae']=='outside'
            assert s['parent']==inv[src.name]['sha'] and not ({'curve','evals'}&s.keys())
            shutil.copyfile(p,HERE/p.name)
            assert digest(HERE/p.name)==meta['sha']
        states[u]=dict(name=p.name,total=s['total'],counts=s['counts'],pool=len(s['roots']),
                       worlds=len(set(r[0] for r in s['roots'])),next_seed=s['next_seed'],cost=s['cost'],
                       train_s=s['train_s'],worker_s=s['worker_s'],bytes=p.stat().st_size,
                       adam_step=[int(m['step']) for m in opt.state.values()],lr=opt.param_groups[0]['lr'],
                       stop=s.get('stop'),bad_evals=s.get('bad_evals'),window=s.get('window'))
    start,end=min(states),max(states)
    paths=sorted(RUN.glob('update-*.json.gz'))
    assert len(paths)==end-start+1
    records=[]; dev=[]; batchrows=[]
    counts=Counter(states[start]['counts'])
    worlds=set()
    with zipfile.ZipFile(HERE/'training-records.zip','w') as z:
        for u,p in enumerate(paths,start):
            assert p.name==f'update-{u:07}.json.gz'
            z.write(p,p.name)
            r=read(p)
            if u==start:
                dev.append(row(u,states[u]['total'],'initial',r['initial']))
                continue
            assert r['update']==u
            if u-1 in states:assert r['behavior']==inv[states[u-1]['name']]['weights']
            effective=Counter()
            for seed,_,t,prefix,status,n in r['visits']:
                if t=='A':
                    assert prefix==0 and seed not in worlds
                    worlds.add(seed)
                if status in VALID:effective[t]+=n
            counts.update(effective)
            assert sum(counts.values())==r['total']
            if u in states:assert counts==states[u]['counts']
            if 'dev' in r:dev.append(row(u,r['total'],'historical',r['dev']))
            assert all(math.isfinite(v) for v in r['metrics'].values())
            records.append(r)
            batchrows.append(dict(update=u,total=r['total'],executed=sum(v[-1] for v in r['visits']),
                effective=sum(effective.values()),A=effective['A'],B=effective['B'],C=effective['C'],**r['metrics']))
    assert sorted(worlds)==list(range(states[start]['next_seed'],states[end]['next_seed']))
    if not inv['latest.pt']['historical']:
        dev.append(row(end,states[end]['total'],'post-run',inv['latest.pt']['metrics']))
    write_csv('development.csv',dev);write_csv('updates.csv',batchrows)
    series=[]
    for prev,ev in zip(dev,dev[1:]):
        group=records[prev['update']-start:ev['update']-start]
        a=tally(group,'A')
        series.append(row(ev['update'],ev['total'],'on-policy-A',dict(**a,
                 mean_floor=sum(g['tasks']['A']['mean_floor']*g['tasks']['A']['n'] for g in group)/a['n'])))
    write_csv('training-A.csv',series)
    tasks={t:tally(records,t) for t in 'ABC'}
    segments=[]
    for a,b in zip(sorted(states),sorted(states)[1:]):
        group=records[a-start:b-start]
        d=states[b]['total']-states[a]['total']; w=states[b]['cost']-states[a]['cost']
        segments.append(dict(first=a+1,last=b,decisions=d,wall_s=w,per_s=d/w,
           train_s=states[b]['train_s']-states[a]['train_s'],worker_s=states[b]['worker_s']-states[a]['worker_s'],
           tasks={t:tally(group,t) for t in 'ABC'},mean_metrics={k:statistics.mean(r['metrics'][k] for r in group) for k in group[0]['metrics']}))
    phase=[]
    for t,m in tasks.items():
        for p,n in sorted(m['calls'].items()):
            phase.append(dict(task=t,phase=p,attempted_calls=n,kept=m['kept'][p],admitted=m['kept'][p]/n,
               trunc_ends=sum(k for endphase,s,k in m['end_phase'] if endphase==p and s=='Truncated'),
               loop_ends=sum(k for endphase,s,k in m['end_phase'] if endphase==p and s=='PolicyNavigationLoop')))
    write_csv('phase-admission.csv',phase)
    save('ledger.json',dict(checkpoints=states,tasks=tasks,segments=segments,start=start,end=end,
       valid=sum(m['effective'] for m in tasks.values()),executed=sum(m['raw'] for m in tasks.values()),
       wall_s=states[end]['cost']-states[start]['cost'],worker_s=states[end]['worker_s']-states[start]['worker_s'],
       ppo_s=states[end]['train_s']-states[start]['train_s'],archive=digest(HERE/'training-records.zip'),
       stop_marker=(RUN/'STOP_AFTER_UPDATE').exists(),fault=(RUN/'fault.json.gz').exists(),
       record_span_s=paths[-1].stat().st_mtime-paths[0].stat().st_mtime,
       max_parity=max(r['metrics']['parity'] for r in records),dev_count=len(dev),historical_dev=len(dev)-int(not inv['latest.pt']['historical'])))


if __name__=='__main__':main()
