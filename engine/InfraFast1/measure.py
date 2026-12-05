"""Dynamic independent worlds, identical lane topology and tape audit for each arm."""
import argparse
import concurrent.futures
import json
import multiprocessing as mp
import queue
import time
import traceback

from fast1_paths import ARMS, ASSET, OUT, PANEL, PINS, RAW, save, sha
from guard import cpu, peak


def process_loop(threads, tasks, done, arm, mode, service, tensors):
    try:
        if (RAW/'pause-before-pool').exists():
            raise InterruptedError('Paused at a configuration boundary for the requested physical review')
        from pipeline import Lane
        def loop(index):
            lane = None
            try:
                lane = Lane(arm, mode, service[index] if service else None, tensors)
                while True:
                    task = tasks.get()
                    if task is None:
                        break
                    seed, capture, archive = task
                    row = lane.run(seed, capture, archive=archive)
                    done.put(('row',row))
            except BaseException:
                done.put(('error',traceback.format_exc()))
                raise
            finally:
                if lane is not None:
                    lane.close()
        with concurrent.futures.ThreadPoolExecutor(threads) as pool:
            futures = [pool.submit(loop,i) for i in range(threads)]
            for future in concurrent.futures.as_completed(futures):
                future.result()
    except BaseException:
        done.put(('error',traceback.format_exc()))
        raise


def config(arm, mode, lanes, seeds, rounds, *, capture=False, service=None, tensors=False, experience=None):
    ctx = mp.get_context('spawn')
    tasks, done = ctx.Queue(), ctx.Queue()
    def clock():
        return time.time(),cpu()
    started, initial_cpu = clock()
    threads = 2 if lanes==16 else 1
    procs = [ctx.Process(target=process_loop,args=(threads,tasks,done,arm,mode,
             service[i:i+threads] if service else None,tensors)) for i in range(0,lanes,threads)]
    for proc in procs:
        proc.start()
    batches = []
    success = False
    try:
        for repeat in range(rounds):
            begin, before = (started,initial_cpu) if repeat==0 else clock()
            for seed in seeds:
                tasks.put((seed,capture,f'{experience}/pass-{repeat}' if experience else None))
            rows = []
            while len(rows)<len(seeds):
                try:
                    kind, result = done.get(timeout=2)
                except queue.Empty:
                    if any(not p.is_alive() for p in procs):
                        raise RuntimeError([p.exitcode for p in procs])
                    continue
                if kind=='error':
                    raise RuntimeError(result)
                rows.append(result)
            stop,after = clock()
            assert sorted(r['seed'] for r in rows)==sorted(seeds)
            batches.append(dict(cold=repeat==0,start=begin,end=stop,wall=stop-begin,cpu=after-before,
                                peak_job_mb=peak(),rows=sorted(rows,key=lambda r:r['seed'])))
        success = True
    finally:
        if success:
            for _ in range(lanes):
                tasks.put(None)
        else:
            for proc in procs:
                proc.terminate()
        for proc in procs:
            proc.join()
        tasks.close()
        done.close()
    assert all(proc.exitcode==0 for proc in procs)
    return dict(arm=arm,mode=mode,lanes=lanes,processes=len(procs),threads=threads,batches=batches)


def verify_pins():
    for key in ('combat','value','card_rewards','outside','outside_metadata','greedy','open'):
        pin = PINS['assets'][key]
        assert sha(ASSET/pin['path'])==pin['sha256']
    for _,_,pin in ARMS.values():
        assert sha(ASSET/pin['path'])==pin['sha256']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('phase',choices=['smoke','accept','formal','accept-proof','reuse','accept-compact','produce'])
    parser.add_argument('--lanes',type=int,nargs='+',default=[1,8,16])
    parser.add_argument('--arms',nargs='+',default=list(ARMS),choices=ARMS)
    parser.add_argument('--n',type=int,default=len(PANEL))
    parser.add_argument('--reps',type=int,nargs='+',default=[0,1])
    opt = parser.parse_args()
    verify_pins()
    seeds = PANEL[:opt.n]
    assert 0 < len(seeds) == opt.n
    if opt.phase=='produce':
        builds=json.loads((OUT/'build-compact.json').read_bytes())
        for entry in builds.values():
            assert sha(ASSET/entry['binary'])==entry['sha256']
        for arm in opt.arms:
            for lanes in opt.lanes:
                name=f'produce-{arm}-{lanes}-{len(seeds)}'
                target=OUT/(name+'.json')
                if not target.exists():
                    save(target,config(arm,'compact',lanes,seeds,1,experience=name))
                print(target,flush=True)
        return
    timed = opt.phase in ('formal','reuse')
    for rep in (opt.reps if timed else [0]):
        settings = [(a,n) for a in opt.arms for n in opt.lanes]
        if rep%2:
            settings.reverse()
        for arm, lanes in settings:
            modes = ['original','warm-proof'] if opt.phase=='reuse' else ['original','optimized']
            if opt.phase=='accept-proof':
                modes = ['warm-proof']
            if opt.phase=='accept-compact':
                modes = ['compact']
            for mode in (modes[::-1] if rep%2 else modes):
                name = f'{opt.phase}-{arm}-{lanes}-{mode}-{rep}-{opt.n}.json'
                target = OUT/name
                if target.exists():
                    continue
                record = config(arm,mode,lanes,seeds,2 if timed else 1,
                                capture=not timed,experience=target.stem if timed else None)
                for batch in record['batches']:
                    for row in batch['rows']:
                        ident = row['identity']
                        if timed or mode!='original':
                            import gzip
                            expected_path = RAW/'acceptance'/arm/'original'/f"{row['seed']}.json.gz"
                            raw = gzip.decompress(expected_path.read_bytes())
                            expected = json.loads(raw)['summary']
                            assert {k:v for k,v in ident.items() if k!='witness'}==expected, (name,row['seed'])
                            if 'witness' in ident:
                                import hashlib
                                assert ident['witness']==hashlib.sha256(raw).hexdigest(), (name,row['seed'],'witness')
                save(target, record)
                print(name,[(round(b['wall'],3),len(b['rows'])) for b in record['batches']],flush=True)


if __name__ == '__main__':
    main()
