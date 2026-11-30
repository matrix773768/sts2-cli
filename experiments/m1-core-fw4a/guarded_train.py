"""Opt-in FW4A PPO entry point. A frozen evaluation never invokes this module's main."""
import argparse
import json
import math
import msvcrt
import os
import random
import shutil
import sys
import time
from collections import Counter
from pathlib import Path
import torch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'m1-core-fw2'))
from train import Policy, Runner, WORLD, atomic_save, digest, job, save_gz, summary, VALID
from credit import update

CADENCE=750_000
FRACTIONS={'A':.5,'B':.3,'C':.2}
# Twice the approximate healthy launch fan-out; keep an absolute work bound
# even when most runs time out and the smoothed valid length goes to zero.
CAP={'A':32,'B':42,'C':80}
ENGINE=WORLD/'fw4a-build/target/release/fw4a.exe'


def stage_counts(rows):
    calls,kept,ends=Counter(),Counter(),Counter()
    for r in rows:
        calls.update(r.get('counts',{}))
        if r['status'] in VALID:kept.update(r.get('counts',{}))
        ends[(r.get('end',{}).get('phase','unknown'),r['status'])]+=1
    return dict(calls=dict(calls),kept=dict(kept),
                terminal_by_phase=[[p,s,n] for (p,s),n in sorted(ends.items())])


def commit_record(out,st,model,opt,rng,exe,record):
    # An ahead-of-checkpoint record left by a crash is replaced on retry.
    # Readers only consume records through latest.state.update.
    save_gz(out/f"update-{st['update']:07}.json.gz",record)
    atomic_save(dict(model=model.state_dict(),optimizer=opt.state_dict(),random=rng.getstate(),
                     torch=torch.get_rng_state(),state=st,exe=exe,contract='fw4a-v1'),out/'latest.pt')
    aliases(out,st)


def aliases(out,st):
    names=[]
    if st.get('best_update')==st['update']:names.append('best.pt')
    if st.get('milestone_update')==st['update']:names.append(f"decisions-{st['total']}.pt")
    for name in names:
        tmp=out/(name+'.copying')
        shutil.copyfile(out/'latest.pt',tmp)
        os.replace(tmp,out/name)


def dev(runner):
    runs,_=runner.collect([dict(job(53_000_000+i,i,mode='greedy'),contract='repair') for i in range(96)])
    return runs,summary(runs)


def assess(st,runs,m):
    rank=[m['status'].get('Victory',0),m['reach'][2],m['reach'][1],m['mean_floor'] or 0.]
    if st.get('best_rank') is None or rank>st['best_rank']:
        st['best_rank'],st['best_update']=rank,st['update']
    bad=sum(r['status'] not in {'Victory','Death'} for r in runs)/len(runs)>=.25
    window=st['window']
    poor=window['actions']>0 and window['valid']/window['actions']<.25
    st['bad_evals']=st.get('bad_evals',0)+1 if bad or poor else 0
    st['window']={'actions':0,'valid':0}
    if st['bad_evals']>=2:st['stop']='two consecutive severe evaluations'
    if any(r['status'] in ('EnginePanic','Illegal','EmptyMenu') for r in runs):
        st['stop']='engine or binding fault'


def start_state(source,exe):
    cp=torch.load(source,map_location='cpu',weights_only=False)
    if cp.get('contract')=='fw4a-v1':
        if cp['exe']!=exe:raise ValueError('FW4A collector identity mismatch')
        return cp
    legacy=WORLD/'fw1-build/target/release/fw1.exe'
    if cp['exe']!=digest(legacy):raise ValueError('unrecognized source engine')
    old=cp['state']
    # Legacy prefixes are physical menu indices; the new collector deliberately
    # stores the same physical indices. Neither decision history nor optimizer is reset.
    st={k:old[k] for k in ('update','total','counts','avg','next_seed','roots','cost','train_s','worker_s','wins')}
    st.update(parent=digest(source),parent_update=st['update'],origin_total=st['total'],
              fixed_gae='outside',window={'actions':0,'valid':0},bad_evals=0,stop=None)
    cp.update(state=st,exe=exe,contract='fw4a-v1')
    return cp


def train(args):
    runner=Runner(ENGINE,args.out/'scratch',args.workers)
    runner.gae='outside'
    exe=digest(ENGINE)
    local=args.out/'latest.pt'
    if local.exists() and args.source:raise ValueError('Resume without --source')
    source=local if local.exists() else args.source
    if not source:raise ValueError('Choose a complete source checkpoint')
    cp=start_state(source,exe)
    st=cp['state']
    model=Policy()
    model.load_state_dict(cp['model'])
    opt=torch.optim.Adam(model.parameters(),lr=.002)
    opt.load_state_dict(cp['optimizer'])
    rng=random.Random()
    rng.setstate(cp['random'])
    torch.set_rng_state(cp['torch'])
    model.export(runner.weights)
    if local.exists():aliases(args.out,st)
    if st.get('stop'):raise RuntimeError(st['stop'])
    base_cost=st['cost']
    base_worker=st['worker_s']
    start=time.monotonic()
    if not local.exists():
        rows,m=dev(runner)
        assess(st,rows,m)
        st['cost']=base_cost+time.monotonic()-start
        st['worker_s']=base_worker+runner.worker_s
        commit_record(args.out,st,model,opt,rng,exe,dict(initial=m,dev_stages=stage_counts(rows),weights=digest(runner.weights)))
    while not st.get('stop') and time.monotonic()-start<args.minutes*60 and not (args.out/'STOP_AFTER_UPDATE').exists():
        jobs=[]
        for t,f in FRACTIONS.items():
            pool=[r for r in st['roots'] if t=='C' or r[3]>=2 or r[4]=='Boss']
            count=min(CAP[t],max(1,round(4096*f/max(1,st['avg'][t]))))
            for _ in range(count):
                if t=='A' or not pool:
                    j=job(st['next_seed'],rng.getrandbits(63))
                    st['next_seed']+=1
                else:
                    seed,prefix,*_=rng.choice(pool)
                    j=job(seed,rng.getrandbits(63),t,prefix)
                jobs.append(dict(j,contract='repair'))
        behavior=digest(runner.weights)
        rows,data=runner.collect(jobs,training=True)
        if not data or any(r['status'] in ('EnginePanic','Illegal','EmptyMenu') for r in rows):
            # Preserve last committed good state. Fault decisions do not update Adam or RNG.
            save_gz(args.out/'fault.json.gz',dict(after_update=st['update'],jobs=jobs,status=[r['status'] for r in rows]))
            (args.out/'STOP_AFTER_UPDATE').touch()
            raise RuntimeError('empty effective batch or collector fault; see fault.json.gz')
        old=st['total']
        effective=Counter(d[-1] for d in data)
        for t in FRACTIONS:
            part=[r for r in rows if r['task']==t]
            if part:st['avg'][t]=max(5,.65*st['avg'][t]+.35*effective[t]/len(part))
            st['counts'][t]+=effective[t]
        for r in rows:
            if r['task']=='A':
                st['roots'].extend((r['seed'],r['actions'][:pos],floor,act,room)
                    for pos,floor,act,room in r.get('roots',[]) if act>=2 or room in ('Boss','Elite'))
        st['roots']=st['roots'][-2500:]
        t0=time.monotonic()
        metrics=update(model,opt,data,1.)
        if not all(math.isfinite(v) for v in metrics.values()):raise RuntimeError('nonfinite PPO diagnostics')
        st['train_s']+=time.monotonic()-t0
        model.export(runner.weights)
        st['update']+=1
        st['total']+=len(data)
        assert sum(st['counts'].values())==st['total']
        st['window']['actions']+=sum(len(r['actions']) for r in rows)
        st['window']['valid']+=len(data)
        record=dict(update=st['update'],total=st['total'],behavior=behavior,metrics=metrics,
                    visits=[[r['seed'],r['rng'],r['task'],r.get('prefix_len'),r['status'],len(r['actions'])] for r in rows],
                    tasks={t:dict(**summary(part),**stage_counts(part)) for t in FRACTIONS
                           if (part:=[r for r in rows if r['task']==t])})
        if (old-st['origin_total'])//CADENCE<(st['total']-st['origin_total'])//CADENCE:
            st['milestone_update']=st['update']
        if st['update']%40==0 or st.get('milestone_update')==st['update']:
            runs,m=dev(runner)
            record.update(dev=m,dev_weights=digest(runner.weights),window=st['window'],dev_stages=stage_counts(runs))
            assess(st,runs,m)
        st['worker_s']=base_worker+runner.worker_s
        st['cost']=base_cost+time.monotonic()-start
        commit_record(args.out,st,model,opt,rng,exe,record)
        if st['update']%10==0 or st.get('stop'):print(st['update'],st['total'],st.get('stop'),flush=True)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--minutes',type=float,required=True)
    p.add_argument('--workers',type=int,default=3)
    args=p.parse_args()
    if args.minutes<=0 or args.workers<1:raise ValueError('positive budget and workers required')
    args.out=args.out.resolve()
    if args.out.exists() and not (args.out/'latest.pt').exists() and any(args.out.iterdir()):
        raise ValueError('new branch needs an empty directory')
    if (args.out/'latest.pt').exists():
        cp=torch.load(args.out/'latest.pt',weights_only=False,map_location='cpu')
        if cp.get('contract')!='fw4a-v1':raise ValueError('use a fresh output directory for a legacy fork')
    args.out.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(1)
    with (args.out/'writer.lock').open('a+b') as guard:
        guard.seek(0)
        msvcrt.locking(guard.fileno(),msvcrt.LK_NBLCK,1)
        train(args)


if __name__=='__main__':main()
