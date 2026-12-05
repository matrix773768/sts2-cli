"""Real public C tensors from new development worlds, with authenticated concurrent request/reply."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
import os
import pickle
from multiprocessing import Pipe
import subprocess
import sys
import threading
import time

from fast1_paths import ARMS, HERE, OUT, PANEL, RAW, REPO, save


@contextmanager
def server(device,width,wait,slots,bucket,n,name):
    connections,ends = zip(*(Pipe(duplex=True) for _ in range(n)))
    handles = [end.fileno() for end in ends]
    startup = subprocess.STARTUPINFO(lpAttributeList={'handle_list':handles})
    exe = REPO.parent/'rep3e-build/venv/Scripts/python.exe' if device=='cuda' else sys.executable
    args = [exe,'-u',HERE/'service.py',json.dumps(handles),device,str(width),str(wait),str(slots),str(int(bucket)),name]
    try:
        for h in handles:
            os.set_handle_inheritable(h,True)
        proc = subprocess.Popen(args,stdout=subprocess.PIPE,startupinfo=startup,close_fds=True,
                                creationflags=subprocess.CREATE_NO_WINDOW)
    finally:
        for end in ends:
            end.close()
    try:
        assert proc.stdout.readline().strip()==b'READY'
        yield connections
        if proc.wait(timeout=60):
            raise RuntimeError('Batch server failed')
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        proc.stdout.close()
        for conn in connections:
            conn.close()


def capture():
    from pipeline import Lane
    for arm in ARMS:
        lane = Lane(arm,'original',capture_tensors=True)
        try:
            for seed in PANEL[:4]:
                lane.run(seed)
        finally:
            lane.close()


def inputs():
    rows = []
    for path in sorted((RAW/'tensors').glob('*.pkl')):
        rows.extend((f'{path.stem}/{i}',*r) for i,r in enumerate(pickle.loads(path.read_bytes())[:16]))
    assert len(rows)>=120
    return rows


def run_micro():
    from batch_client import Client
    import numpy as np
    import torch
    from service import model
    from guard import cpu
    data = inputs()
    net = model('cpu')
    def single(item):
        (t,idx,g,y),_ = item[1:]
        return net(torch.from_numpy(t),torch.from_numpy(idx),g).numpy()
    with torch.inference_mode():
        for item in data:
            assert np.array_equal(single(item).view(np.uint32),item[1][3].view(np.uint32))
        ref = []
        for rep in range(3):
            start = time.perf_counter()
            for item in data:
                single(item)
            ref.append(time.perf_counter()-start)
    save(OUT/'reference-micro.json',dict(menus=len(data),seconds=ref,bitwise=True))
    n = 16
    for device in ('cpu','cuda'):
        for width,wait,slots,bucket in [(1,0,1,False),(4,0,1,False),(4,350,1,False),
                                      (16,1000,1,False),(16,1000,2,False),(16,1000,2,True)]:
            name = f'micro-{device}-{width}-{wait}-{slots}-{int(bucket)}'
            dest = OUT/'micro'/(name+'.json')
            if dest.exists():
                continue
            with server(device,width,wait,slots,bucket,n,name) as addr:
                barrier = threading.Barrier(n)
                def run(lane):
                    client = Client(addr[lane])
                    rows = []
                    try:
                        t,idx,g,y = data[lane][1]
                        client.forward(t,idx,g,y)
                        for rep in range(2):
                            barrier.wait(timeout=120)
                            for item in data[lane::n]:
                                ident,(t,idx,g,y),(hp,terminal,ans) = item
                                t0 = time.perf_counter_ns()
                                pred = client.forward(t,idx,g,y)
                                pred_iter = iter(pred.tolist())
                                new = [h if term else h-next(pred_iter) for h,term in zip(hp,terminal)]
                                orig_iter = iter(y.tolist())
                                old = [h if term else h-next(orig_iter) for h,term in zip(hp,terminal)]
                                live = [i for i,t in enumerate(terminal) if not t or hp[i]>0] or list(range(len(hp)))
                                order = sorted(live,key=new.__getitem__,reverse=True)
                                near = len(order)>1 and new[order[0]]-new[order[1]]<=1e-4
                                fallback = 0
                                if rep==1 and near:
                                    start = time.perf_counter_ns()
                                    with torch.inference_mode():
                                        exact = single(item)
                                    fallback = time.perf_counter_ns()-start
                                    assert np.array_equal(exact.view(np.uint32),y.view(np.uint32))
                                i,j = np.triu_indices(len(old),1)
                                a,b = np.asarray(old),np.asarray(new)
                                changes = np.sign(a[i]-a[j])!=np.sign(b[i]-b[j])
                                rows.append(dict(id=ident,rep=rep,start=t0,stop=time.perf_counter_ns(),
                                          max_abs=client.calls[-1]['max_abs'],roundtrip_ns=client.calls[-1]['ns'],
                                          wire_bytes=client.calls[-1]['bytes'],flip=order[0]!=ans,near=near,
                                          pairs=len(changes),order_changes=int(changes.sum()),fallback_ns=fallback,
                                          unflagged_flip=order[0]!=ans and not near))
                    finally:
                        client.close()
                    return rows
                with ThreadPoolExecutor(n) as workers:
                    rows = [r for rs in workers.map(run,range(n)) for r in rs]
            save(dest,dict(config=name,menus=len(data),rows=rows))
            print(name,len(rows),flush=True)


def online():
    import json
    from measure import config
    for mode,deployment in [('reference','reference'),('cpu','shadow'),('cuda','shadow'),
                            ('cpu','research'),('cuda','research'),('cuda','fallback')]:
        name = 'online-A32-16-'+mode+'-'+deployment
        dest = OUT/(name+'.json')
        if dest.exists():
            continue
        def run(addr):
            return config('A32','optimized',16,PANEL,2,service=addr)
        if mode=='reference':
            trial = run(None)
        else:
            with server(mode,8,350,2,False,16,name) as addr:
                trial = run([(conn,deployment) for conn in addr])
        ref = json.loads((OUT/'accept-A32-8-original-0-32.json').read_bytes())['batches'][0]['rows']
        mismatches = []
        for b in trial['batches']:
            for r in b['rows']:
                expected = next(q['identity'] for q in ref if q['seed']==r['seed'])
                different = [k for k,v in r['identity'].items() if expected[k]!=v]
                if deployment in ('reference','shadow'):
                    assert not different
                if different:
                    mismatches.append(dict(cold=b['cold'],seed=r['seed'],fields=different))
        trial['development_only'] = deployment in ('research','fallback')
        trial['mismatches'] = mismatches
        save(dest,trial)
        print(name,[b['wall'] for b in trial['batches']],flush=True)


if __name__=='__main__':
    {'capture':capture,'micro':run_micro,'online':online}[sys.argv[1]]()
