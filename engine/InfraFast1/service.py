"""Research-only FP32 ready queue. The reference collector does not depend on this module."""
import ast
import json
from collections import deque
from concurrent.futures import ThreadPoolExecutor, Future
from multiprocessing.connection import PipeConnection
import struct
import sys
import threading
import time

import numpy as np
import torch

from batch_client import unpack
from fast1_paths import ASSET, OUT, PINS, REPO, save, sha

ns = time.perf_counter_ns


def model(device):
    torch.set_num_threads(1)
    torch.set_float32_matmul_precision('highest')
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    # The separate CUDA installation has no research Python dependencies.
    src = REPO/'engine/CombatValue/train.py'
    node, = [n for n in ast.parse(src.read_text(encoding='utf8')).body if isinstance(n,ast.ClassDef) and n.name=='Value']
    scope = dict(torch=torch,nn=torch.nn)
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(src),'exec'),scope)
    pin = PINS['assets']['value']
    path = ASSET/pin['path']
    assert sha(path)==pin['sha256']
    net = scope['Value']()
    net.load_state_dict(torch.load(path,map_location='cpu',weights_only=False)['model'])
    return net.eval().to(device)


class Engine:
    def __init__(self, device, width, wait_us, slots, buckets):
        self.device = device
        self.net = model(device)
        self.width, self.wait_ns, self.slots, self.buckets = width,wait_us*1000,slots,buckets
        self.ready = deque()
        self.condition = threading.Condition()
        self.active = self.clients = self.blocked = 0
        self.closed = False
        self.batches = []
        self.local = threading.local()

    def request(self, item):
        future = Future()
        with self.condition:
            self.ready.append((ns(),item,future))
            self.blocked += 1
            self.condition.notify_all()
        try:
            return future.result()
        finally:
            with self.condition:
                self.blocked -= 1

    @torch.inference_mode()
    def evaluate(self, batch):
        begin = ns()
        parts = [r[1] for r in batch]
        width = max(idx.shape[1] for _,_,idx,_ in parts)
        groups = max(g for _,_,_,g in parts)
        rows = sum(len(idx) for _,_,idx,_ in parts)
        table = np.concatenate([t for _,t,_,_ in parts])
        arr = np.zeros((rows,width),np.int32)
        pos = offset = 0
        for _,t,idx,_ in parts:
            dest = arr[pos:pos+len(idx),:idx.shape[1]]
            np.add(idx,offset,out=dest,where=idx!=0)
            pos += len(idx)
            offset += len(t)
        packed = ns()
        h2d = d2h = 0.
        cpu_pack = torch.from_numpy(table),torch.from_numpy(arr)
        if self.device=='cuda':
            if not hasattr(self.local,'stream'):
                self.local.stream = torch.cuda.Stream()
                self.local.buffers = {}
            stream = self.local.stream
            def pinned(tag, source):
                cache = self.local.buffers
                n = source.numel()
                if tag not in cache or cache[tag].numel()<n:
                    cache[tag] = torch.empty(n,dtype=source.dtype,pin_memory=True)
                return cache[tag][:n].view_as(source)
            with torch.cuda.stream(stream):
                a,b,c,d = [torch.cuda.Event(enable_timing=True) for _ in range(4)]
                ht,hi = [pinned(tag,v).copy_(v) for tag,v in zip(('table','index'),cpu_pack)]
                a.record()
                gt,gi = ht.to('cuda',non_blocking=True),hi.to('cuda',non_blocking=True)
                b.record()
                pred = self.net(gt,gi,groups)
                c.record()
                out = pinned('output',pred)
                out.copy_(pred,non_blocking=True)
                d.record()
                d.synchronize()
                h2d,forward,d2h = a.elapsed_time(b)*1e6,b.elapsed_time(c)*1e6,c.elapsed_time(d)*1e6
        else:
            t = ns()
            out = self.net(*cpu_pack,groups)
            forward = ns()-t
        finish = ns()
        pos = 0
        for (_,_,idx,_),(_,_,result) in zip(parts,batch):
            result.set_result(out[pos:pos+len(idx)].numpy().tobytes())
            pos += len(idx)
        return dict(menus=len(parts),width=width,rows=rows,groups=groups,table_rows=len(table),
                    queue_ns=[begin-r[0] for r in batch],pack_ns=packed-begin,h2d_ns=h2d,forward_ns=forward,
                    d2h_ns=d2h,service_ns=finish-begin,return_split_ns=ns()-finish)

    def complete(self, future, batch):
        with self.condition:
            try:
                self.batches.append(future.result())
            except BaseException as exc:
                for _,_,f in batch:
                    if not f.done():
                        f.set_exception(exc)
            self.active -= 1
            self.condition.notify_all()

    @staticmethod
    def bucket(request):
        idx = request[1][2]
        return ((idx.shape[0]-1).bit_length(),(idx.shape[1]-1).bit_length())

    def loop(self):
        with ThreadPoolExecutor(self.slots) as pool, self.condition:
            while not self.closed or self.ready or self.active:
                if not self.ready or self.active==self.slots:
                    self.condition.wait()
                    continue
                remain = self.ready[0][0]+self.wait_ns-ns()
                if len(self.ready)<self.width and remain>0 and self.blocked<self.clients:
                    self.condition.wait(remain/1e9)
                    continue
                batch = [self.ready.popleft()]
                if self.buckets:
                    key = self.bucket(batch[0])
                    # Oldest request is always served; unmatched menus retain their arrival order.
                    for item in list(self.ready):
                        if len(batch)==self.width:
                            break
                        if self.bucket(item)==key:
                            self.ready.remove(item)
                            batch.append(item)
                else:
                    while self.ready and len(batch)<self.width:
                        batch.append(self.ready.popleft())
                self.active += 1
                future = pool.submit(self.evaluate,batch)
                future.add_done_callback(lambda f,b=batch:self.complete(f,b))


def serve(handles, device, width, wait, slots, buckets, target):
    engine = Engine(device,width,wait,slots,buckets)
    scheduler = threading.Thread(target=engine.loop)
    scheduler.start()
    def handle(conn):
        with engine.condition:
            engine.clients += 1
            engine.condition.notify_all()
        try:
            with conn:
                while True:
                    try:
                        payload = conn.recv_bytes()
                    except EOFError:
                        return
                    if not payload:
                        return
                    item = unpack(payload)
                    response = engine.request(item)
                    conn.send_bytes(struct.pack('<I',item[0])+response)
        finally:
            with engine.condition:
                engine.clients -= 1
                engine.condition.notify_all()
    try:
        with ThreadPoolExecutor(len(handles)) as readers:
            tasks = [readers.submit(handle,PipeConnection(h)) for h in handles]
            print('READY',flush=True)
            for task in tasks:
                task.result()
    finally:
        with engine.condition:
            engine.closed = True
            engine.condition.notify_all()
        scheduler.join()
    save(OUT/'service'/(target+'.json'),dict(device=device,torch=torch.__version__,width=width,wait_us=wait,
         slots=slots,buckets=buckets,clients=len(handles),batches=engine.batches))


if __name__=='__main__':
    handles, device, width, wait, slots, buckets, target = sys.argv[1:]
    serve(json.loads(handles),device,int(width),int(wait),int(slots),bool(int(buckets)),target)
