"""Single resumable FW1 line. Checkpoints commit the RNG states and curriculum pool together."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import random
import shutil
import subprocess
import time

import torch
from credit import Policy, read, update

HERE = Path(__file__).resolve().parent
WORLD = HERE.parents[2]
MILESTONES = [100_000,300_000,1_000_000,3_000_000,10_000_000]
VALID = {'Victory','Death','BattleVictory'}

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def atomic_save(obj, path):
    tmp = path.with_suffix('.partial')
    torch.save(obj, tmp)
    tmp.replace(path)

def job(seed, rng, task='A', prefix=(), mode='sample'):
    return dict(seed=seed,rng=rng,task=task,prefix=prefix,mode=mode)

class Runner:
    def __init__(self, exe, tmp, workers):
        self.exe, self.tmp, self.workers = exe, tmp, workers
        tmp.mkdir(parents=True,exist_ok=True)
        self.weights = tmp/'deploy.f32'
        self.worker_s = 0.
        self.gae='outside'

    def collect(self, jobs, training=False, scale=1.):
        def shard(i):
            assigned = jobs[i::self.workers]
            jf, bf = self.tmp/f'jobs{i}.json', self.tmp/f'batch{i}.bin'
            jf.write_text(json.dumps(assigned))
            started=time.perf_counter()
            result = subprocess.run([self.exe,self.weights,jf,bf],stdout=subprocess.PIPE,check=True)
            rows = [json.loads(x) for x in result.stdout.splitlines()]
            assert len(rows)==len(assigned)
            for row,j in zip(rows,assigned):
                assert (row['seed'],row['rng'])==(j['seed'],j['rng'])
                row['job']=j
            episodes=[(r['task'],len(r['actions'])) for r in rows if r['status'] in VALID]
            return rows, read(bf,scale,episodes,self.gae) if training else [], time.perf_counter()-started
        with ThreadPoolExecutor(self.workers) as pool:
            parts=list(pool.map(shard,range(min(len(jobs),self.workers))))
        self.worker_s+=sum(x[2] for x in parts)
        order={j['rng']:i for i,j in enumerate(jobs)}
        return sorted([r for rows,_,_ in parts for r in rows],key=lambda r:order[r['rng']]), [d for _,batch,_ in parts for d in batch]

def summary(rows):
    import statistics
    floors=[r['floor'] for r in rows if 'floor' in r]
    phases=Counter()
    for r in rows: phases.update(r.get('counts',{}))
    return dict(n=len(rows),status=dict(Counter(r['status'] for r in rows)),
                mean_floor=statistics.mean(floors) if floors else None, median_floor=statistics.median(floors) if floors else None,
                reach=[sum(r.get('act',0)>=a for r in rows) for a in (1,2,3)],
                bosses=[(sum(a in r.get('boss_seen',[]) for r in rows),sum(a in r.get('boss_pass',[]) for r in rows)) for a in (1,2,3)],
                policy_calls=phases, end_resource_means={k:statistics.mean(v) for k in ('hp','max_hp','gold','deck','relics','potions') if (v:=[len(r['end'][k]) if isinstance(r['end'][k],list) else r['end'][k] for r in rows if 'end' in r])})

def save_gz(path,obj):
    tmp=path.with_suffix('.tmp')
    with gzip.open(tmp,'wt',encoding='utf8') as f: json.dump(obj,f,separators=(',',':'))
    tmp.replace(path)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--minutes',type=float,default=120,help='additional wall minutes for this invocation')
    parser.add_argument('--workers',type=int,default=3)
    parser.add_argument('--out',type=Path,default=HERE/'main')
    parser.add_argument('--build',type=Path,default=WORLD/'fw1-build')
    parser.add_argument('--updates',type=int)
    parser.add_argument('--stop-at',type=int)
    parser.add_argument('--gae',choices=('outside','atomic'),default='outside')
    args=parser.parse_args()
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    # OS file lock is released on both crash and clean shutdown.
    import msvcrt
    with (out/'writer.lock').open('a+b') as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        train(args,out)

def train(args,out):
    start=time.monotonic()
    torch.set_num_threads(1)
    torch.manual_seed(7451)
    rng=random.Random(48712)
    net=Policy()
    opt=torch.optim.Adam(net.parameters(),lr=.002)
    runner=Runner(args.build/'target/release/fw1.exe',args.build/out.name,args.workers)
    runner.gae=args.gae
    identity=digest(runner.exe)
    latest=out/'latest.pt'
    if not latest.exists():raise FileNotFoundError('Initialize this directory from the common or a sealed FW2 checkpoint first')
    protocol=json.loads((HERE/'protocol.json').read_text())
    milestones=sorted(set(protocol['targets']+[10_000_000]))
    night_run=(out/'origin.json').exists()
    if night_run:milestones=[1_000_000,3_000_000,*range(10_000_000,100_000_001,10_000_000)]
    if latest.exists():
        c=torch.load(latest,map_location='cpu',weights_only=False)
        assert identity==c['exe']
        net.load_state_dict(c['model'])
        opt.load_state_dict(c['optimizer'])
        rng.setstate(c['random'])
        torch.set_rng_state(c['torch'])
        st=c['state']
        if 'fw2_origin' not in st:
            night=out/'origin.json'
            source_sha=json.loads(night.read_text())['origin'] if night.exists() else protocol['origin_sha256']
            assert digest(latest)==source_sha
            st['fw2_origin']=source_sha
        if 'fixed_gae' in st:assert st['fixed_gae']==args.gae
        st['fixed_gae']=args.gae
    else:
        st=dict(update=0,next_seed=1_000_000_000,total=0,counts=Counter(),roots=[],cost=0.,worker_s=0.,train_s=0.,curve=[],evals=[],wins={},avg={'A':120,'B':65,'C':20})
    base_cost=st['cost']
    base_workers=st['worker_s']
    def checkpoint():
        st['cost']=base_cost+time.monotonic()-start
        st['worker_s']=base_workers+runner.worker_s
        atomic_save(dict(model=net.state_dict(),optimizer=opt.state_dict(),random=rng.getstate(),torch=torch.get_rng_state(),state=st,exe=identity),latest)
    def new_job():
        seed=st['next_seed']
        st['next_seed']+=1
        assert seed<2_000_000_000
        return job(seed,rng.getrandbits(63))
    def add_roots(rows):
        for r in rows:
            if r['task']!='A': continue
            for pos,floor,act,room in r.get('roots',[]):
                if act>=2 or room in ('Boss','Elite'):
                    st['roots'].append((r['seed'],r['actions'][:pos],floor,act,room))
        st['roots']=st['roots'][-2500:]
    def witness(rows,label):
        found=False
        for row in rows:
            if row['status']!='Victory' or row['task']!='A' or label in st['wins']:continue
            j=dict(row['job'])
            j['mode']='trace' if j['mode']=='greedy' else 'trace-sample'
            again,_=runner.collect([j])
            replay=again[0]
            assert all(replay[k]==row[k] for k in ('status','end','actions','roots'))
            shutil.copyfile(runner.weights,out/f'first-{label}.f32')
            save_gz(out/f'first-{label}.json.gz',dict(weights=digest(runner.weights),replay=replay))
            st['wins'][label]=dict(seed=j['seed'],update=st['update'],decisions=st['total'],hash=digest(runner.weights))
            atomic_save(dict(model=net.state_dict(),optimizer=opt.state_dict(),decisions=st['total'],state=st,random=rng.getstate(),torch=torch.get_rng_state(),exe=identity),out/f'first-{label}.pt')
            found=True
        return found
    def evaluate():
        rows,_=runner.collect([job(53_000_000+i,i,mode='greedy') for i in range(96)])
        ev=dict(update=st['update'],decisions=st['total'],weights=digest(runner.weights),**summary(rows))
        st['evals'].append(ev)
        save_gz(out/f'dev-{st["update"]}.gz',rows)
        return witness(rows,'independent-greedy')
    def confirm():
        for mode in ('greedy','stochastic'):
            start_seed=54_000_000+len(st.get('confirm',[]))*512
            rows,_=runner.collect([job(start_seed+i,i,mode=mode) for i in range(256)])
            save_gz(out/f'confirm-{start_seed}.gz',rows)
            st.setdefault('confirm',[]).append(dict(seed=start_seed,mode=mode,weights=digest(runner.weights),**summary(rows)))
            witness(rows,'independent-'+mode)
    net.export(runner.weights)
    if not latest.exists():
        if evaluate():confirm()
        donors=[new_job() for _ in range(96)]
        for j in donors:j['mode']='greedy'
        rows,_=runner.collect(donors)
        add_roots(rows)
        save_gz(out/'donors.gz',rows)
        checkpoint()
        shutil.copyfile(latest,out/'warm.pt')
    initial_update=st['update']
    while time.monotonic()-start<args.minutes*60 and (args.updates is None or st['update']-initial_update<args.updates):
        if (out/'STOP_AFTER_UPDATE').exists() or (args.stop_at and st['total']>=args.stop_at):break
        before=time.monotonic()
        old_total=st['total']
        jobs=[]
        for task,fraction in [('A',.5),('B',.3),('C',.2)]:
            candidates=[r for r in st['roots'] if task=='C' or r[3]>=2 or r[4]=='Boss']
            count=max(1,round(4096*fraction/max(1,st['avg'][task])))
            for _ in range(count):
                if task=='A' or not candidates:jobs.append(new_job())
                else:
                    seed,prefix,*_=rng.choice(candidates)
                    jobs.append(job(seed,rng.getrandbits(63),task,prefix))
        scale=1.0
        rows,data=runner.collect(jobs,True,scale)
        if st['update']==protocol['origin_update']:
            reference=args.build/'trajectory'/f'visits-{st["update"]+1:06}.gz'
            with gzip.open(reference,'rt') as stream:expected=json.load(stream)
            observed=[[r['seed'],r['rng'],r['task'],r.get('prefix_len'),r['status'],len(r['actions'])] for r in rows]
            assert observed==expected,'Common-fork first behavior batch differs from A'
            st['fw2_first_batch_match']=dict(episodes=len(rows),decisions=len(data),visits_sha=digest(reference))
        # Normalize and update on exactly the same decision budgets as historical
        # A. All returns were computed on full episodes before this thinning.
        quota=None if night_run else next((m-old_total for m in milestones if old_total<m<old_total+len(data)),None)
        if quota:
            generator=random.Random(930000+old_total)
            selected=sorted(generator.sample(range(len(data)),quota))
            st.setdefault('budget_boundaries',[]).append([old_total,len(data),quota])
            data=[data[i] for i in selected]
        effective=Counter(d[-1] for d in data)
        if witness(rows,'train-sampled'):confirm()
        add_roots(rows)
        for t in ('A','B','C'):
            part=[r for r in rows if r['task']==t]
            n=sum(len(r['actions']) for r in part if r['status'] in VALID)
            st['counts'][t]+=effective[t]
            if part:st['avg'][t]=max(5,.65*st['avg'][t]+.35*n/len(part))
        st['total']+=len(data)
        assert sum(st['counts'].values())==st['total']
        t0=time.monotonic()
        metrics=update(net,opt,data,scale)
        metrics.update(progress_scale=scale,auxiliary_loss_weight=.4,room_floor_reward=.002,preliminary_boss_reward=.05)
        st['train_s']+=time.monotonic()-t0
        st['update']+=1
        step=st['update']
        net.export(runner.weights)
        hit=[m for m in milestones if old_total<m<=st['total']]
        if hit or step%40==0:
            if evaluate():confirm()
        # World identities and restart positions are retained for every repeat.
        audit=[(r['seed'],r['rng'],r['task'],r.get('prefix_len'),r['status'],len(r['actions'])) for r in rows]
        save_gz(out/f'visits-{step:06}.gz',audit)
        st['curve'].append(dict(update=step,total=st['total'],counts=dict(st['counts']),wall=time.monotonic()-before,**metrics,
                                tasks={t:summary([r for r in rows if r['task']==t]) for t in ('A','B','C')}))
        checkpoint()
        for m in hit:shutil.copyfile(latest,out/f'decisions-{m}.pt')
        if step==1 or hit or step%10==0: print(step,st['total'],st['cost'],flush=True)
    if st['evals'][-1]['update']!=st['update']:
        if evaluate():confirm()
    checkpoint()
    for k in ('curve','evals','wins'):
        (out/f'{k}.json').write_text(json.dumps(st[k],ensure_ascii=False))
    print(json.dumps({k:st[k] for k in ('update','total','counts','cost','worker_s','train_s','wins')}),flush=True)

if __name__=='__main__':
    main()

