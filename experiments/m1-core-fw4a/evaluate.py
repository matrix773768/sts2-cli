"""Frozen paired deployments, replay witnesses and one inference-only PPO interface check."""
import gzip
import json
import os
import sys
import time
import zipfile
from collections import Counter
from pathlib import Path
import numpy as np
import torch

HERE=Path(__file__).resolve().parent
FW3=HERE.parent/'m1-core-fw3'
FW2=HERE.parent/'m1-core-fw2'
sys.path.insert(0,str(FW2))
from train import Policy, Runner, WORLD, digest, job, summary, save_gz
from credit import read
from compare import paired

HERE=Path(os.environ.get('FW4A_EVIDENCE_DIR',HERE)).resolve()

TMP=WORLD/'fw4a-work'
BIN=WORLD/'fw4a-build/target/release/fw4a.exe'
MODELS={'FW2':FW2/'evidence/decisions-5037164.pt','10M':FW3/'decisions-10000000.pt',
        '20M':FW3/'decisions-20000000.pt','final':FW3/'latest.pt'}
VALID={'Death','Victory','BattleVictory'}
torch.set_num_threads(1)


def save(name,obj):
    (HERE/name).write_text(json.dumps(obj,indent=1,allow_nan=False)+'\n',encoding='utf8')


def setup(label):
    cp=torch.load(MODELS[label],map_location='cpu',weights_only=False)
    net=Policy()
    net.load_state_dict(cp['model'])
    runner=Runner(BIN,TMP/label,3)
    net.export(runner.weights)
    assert digest(runner.weights)==cp['state']['evals'][-1]['weights']
    return net,runner


def metrics(rows):
    m=summary(rows)
    actions=sum(len(r['actions']) for r in rows)
    return dict(**m,executed=actions,effective=sum(len(r['actions']) for r in rows if r['status'] in VALID),
        cycle_runs=sum(r.get('cycles',0)>0 for r in rows),repeat_runs=sum(r.get('cycles',0)>=2 for r in rows),
        cycles=sum(r.get('cycles',0) for r in rows),mask_runs=sum(bool(r.get('masked')) for r in rows),
        masked=sum(r.get('masked',0) for r in rows),preferred_cancel=sum(r.get('preferred_cancel',0) for r in rows),
        battles=sum(r.get('battles',0) for r in rows),battle_wins=sum(r.get('battles_won',0) for r in rows),
        trunc_phases=dict(Counter(r['end']['phase'] for r in rows if r['status']=='Truncated')),
        unchanged=dict(sum((Counter(r.get('public_no_change',{})) for r in rows),Counter())))


def panel(runner, jobs):
    rows=[]
    for i in range(0,len(jobs),24):
        batch,_=runner.collect(jobs[i:i+24])
        rows.extend(batch)
    assert len(rows)==len(jobs)
    return rows


def witnesses():
    records={}
    with zipfile.ZipFile(FW3/'night-dev.zip') as z:
        for label,step in [('10M',2418),('20M',4768),('final',5935)]:
            _,runner=setup(label)
            dev=json.loads(gzip.decompress(z.read(f'dev-{step}.gz')))
            known=[r for r in dev if r['status']=='Truncated'][:2]
            jobs=[dict(r['job'],audit=True,contract='legacy') for r in known]
            rows=panel(runner,jobs)
            fixed=panel(runner,[dict(j,contract='repair') for j in jobs])
            for old,row,new in zip(known,rows,fixed):
                assert all(row[k]==old[k] for k in ('actions','end','roots','status'))
                assert row['cycles']>2
                assert any(x['certified_returns']>0 for x in row['audit'])
                key=f"{label}-{old['seed']}"
                records[key]=dict(weights=digest(runner.weights),original=row,repaired=new)
    save_gz(HERE/'witnesses.json.gz',records)


def interfaces():
    net,runner=setup('20M')
    # 'sample' only emits behavior records. Never construct an optimizer.
    checks=[]
    total_mask=0
    for block in range(4):
        jobs=[dict(job(85_500_000+i,i),audit=True,contract='repair') for i in range(block*8,(block+1)*8)]
        rows,_=runner.collect(jobs)
        for shard in range(3):
            part=rows[shard::3]
            accepted=[r for r in part if r['status'] in VALID]
            data=read(runner.tmp/f'batch{shard}.bin',1.,[('A',len(r['actions'])) for r in accepted],'outside')
            off=0
            for r in accepted:
                for x in r['audit']:
                    d=data[off+x['step']]
                    assert int(d[4])==x['chosen_actor'] and x['policy_to_engine'][d[4]]==x['chosen']
                    assert len(d[1])==len(x['policy_to_engine'])
                    assert abs(float(d[5])-np.log(x['probability'][d[4]]))<2e-5
                    if x['masked']:
                        assert 'ConfirmDeckSelection' not in [x['legal'][i] for i in x['policy_to_engine']]
                        total_mask+=1
                off+=len(r['actions'])
            assert off==len(data)
            err=0.
            for i in range(0,len(data),256):
                sub=data[i:i+256]
                with torch.no_grad(): logits,v=net(sub)
                lp=logits.log_softmax(-1)[torch.arange(len(sub)),[d[4] for d in sub]]
                err=max(err,(lp-torch.tensor([d[5] for d in sub])).abs().max().item(),
                        (v-torch.tensor([d[6] for d in sub])).abs().max().item())
            assert err<4e-5
            checks.append(dict(decisions=len(data),max_error=err))
        if total_mask:break
    assert total_mask
    save('interface.json',dict(checks=checks,explicitly_checked_masked_rows=total_mask,optimizer_steps=0))


def main():
    HERE.mkdir(parents=True,exist_ok=True)
    if (HERE/'selection.json').exists():
        raise FileExistsError('Sealed panel: choose a fresh FW4A_EVIDENCE_DIR')
    start=time.monotonic()
    witnesses()
    interfaces()
    results={}
    for label in MODELS:
        _,r=setup(label)
        for contract in ('legacy','repair'):
            group=panel(r,[dict(job(83_000_000+i,i,mode='greedy'),contract=contract) for i in range(64)])
            results[label+'-'+contract]=metrics(group)
    save('development.json',results)
    def rank(label):
        m=results[label+'-repair']
        return (m['status'].get('Victory',0),m['reach'][2],m['reach'][1],m['mean_floor'])
    name=max(('20M','final'),key=rank)
    lock=dict(development_first=83000000,dev_n=64,candidate=name,
              order=['win','act3','act2','mean_floor'],model_sha={k:digest(v) for k,v in MODELS.items()},
              engine=digest(BIN),greedy=[84000000,512],stochastic=[85000000,256],
              battle_donors=[86000000,96],rng='200000000 + pair index')
    lockpath=HERE/'selection.json'
    if lockpath.exists(): assert json.loads(lockpath.read_bytes())==lock
    else:save('selection.json',lock)
    print('Locked',name,flush=True)
    arms={'A':('FW2','legacy'),'B':('FW2','repair'),'C':(name,'legacy'),'D':(name,'repair')}
    groups={}
    for arm,(label,contract) in arms.items():
        _,r=setup(label)
        for mode in ('greedy','stochastic'):
            first,n=lock[mode]
            group=panel(r,[dict(job(first+i,200000000+i,mode=mode),contract=contract) for i in range(n)])
            save_gz(HERE/f'confirm-{arm}-{mode}.gz',group)
            groups[arm,mode]=group
            print(arm,mode,metrics(group)['status'],flush=True)
    comparisons={mode:{a+'-'+b:paired(groups[b,mode],groups[a,mode]) for a,b in [('B','A'),('D','C'),('D','B')]}
                 for mode in ('greedy','stochastic')}
    save('confirmation.json',dict(arms=arms,panels={a+'-'+m:metrics(g) for (a,m),g in groups.items()},
        paired=comparisons,elapsed_s_to_confirmation=time.monotonic()-start))
    # Hold both builds, resources, exact opening deal and legal action history equal.
    _,r=setup('FW2')
    donors=panel(r,[dict(job(86000000+i,i,mode='greedy'),contract='legacy') for i in range(96)])
    jobs=[]
    for act in (1,2,3):
        for row in donors:
            roots=[p for p in row['roots'] if p[2]==act]
            if roots:
                pos,floor,_,room=next((p for p in roots if p[3]=='Boss'),roots[-1])
                jobs.append(dict(job(row['seed'],len(jobs),task='C',prefix=row['actions'][:pos],mode='greedy'),
                                 contract='legacy',opening_act=act,room=room))
    by_model={}
    for label in ('FW2',name):
        _,r=setup(label)
        rows=panel(r,jobs)
        save_gz(HERE/f'combat-{label}.gz',rows)
        by_model[label]={str(act):metrics([x for x in rows if x['job']['opening_act']==act])
                         for act in (1,2,3) if any(j['opening_act']==act for j in jobs)}
    save('combat.json',dict(by_model=by_model,selection='last opening per act/world, prefer boss',n=len(jobs),
                            total_evaluation_wall_s=time.monotonic()-start))


if __name__=='__main__':main()
