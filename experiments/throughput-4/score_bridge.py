"""Exact, single-menu FP32 service with identity-checked tensor packets."""
from array import array
from collections import Counter
from multiprocessing import Pipe
import os
from runpy import run_path
import struct
from threading import BoundedSemaphore, Lock, Thread
from time import perf_counter_ns, thread_time_ns

import numpy as np
import torch

from batch_client import compact
from pipeline import j
from pool_bridge import LIMIT, WAIT_S
from stability_entry import REPO, output, save

HEADER = struct.Struct("<6I")
REPLY = struct.Struct("<2I")
TAGS = ("JB", "B40")
MAX_SAMPLES = 80_000


def encode(code, serial, table, idx, groups):
    if (table.ndim != 2 or table.shape[1] != 16 or table.dtype != np.float32 or
            idx.ndim != 2 or idx.dtype != np.int32):
        raise ValueError("invalid public evaluator tensors")
    body = HEADER.pack(code,serial,len(table),*idx.shape,groups) + table.tobytes() + idx.tobytes()
    if len(body)>LIMIT:
        raise ValueError("public evaluator packet exceeds the length ceiling")
    return body


def unpack(raw):
    code,serial,n,rows,width,groups = HEADER.unpack_from(raw)
    if not (code < len(TAGS) and serial and 1 <= n <= LIMIT//64 and 1 <= rows <= 256 and
            1 <= width <= 4096 and 1 <= groups <= 64 and len(raw)==HEADER.size+64*n+4*rows*width):
        raise ValueError("incorrect public evaluator dimensions or length")
    table = np.frombuffer(raw,"<f4",n*16,HEADER.size).reshape(n,16)
    idx = np.frombuffer(raw,"<i4",rows*width,HEADER.size+64*n).reshape(rows,width)
    if idx.min()<0 or idx.max()>=n:
        raise ValueError("public evaluator index is out of range")
    return code,serial,table,idx,groups


def models(device="cpu"):
    # The frozen isolated THROUGHPUT-0 loader checks the two checkpoint fingerprints.
    loader = run_path(str(REPO/"experiments/throughput-0/inference.py"))["models"]
    return loader(device)


class ScoreService:
    def __init__(self, lanes, mode):
        torch.set_num_threads(1)
        torch.set_float32_matmul_precision("highest")
        self.mode = mode
        self.nets = models()
        self.peers = []
        self.workers = BoundedSemaphore(4)
        self.errors = []
        self.handlers = []
        self.counts = {model:Counter() for model in TAGS}
        self.latencies = {model:{name:array("Q") for name in ("queue","compute","service")} for model in TAGS}
        self.stats_lock = Lock()
        self.outstanding = self.peak = 0
        self.start = perf_counter_ns()
        self.sample_limit = int(os.getenv("TP4_SCORE_CAPTURE","0"))
        assert 0 <= self.sample_limit <= 512
        self.sample_n = Counter()
        self.samples = []
        if self.sample_limit:
            (output()/"score-tensors").mkdir()
        for lane in range(lanes):
            server,client = Pipe(duplex=True)
            self.peers.append(client)
            thread = Thread(target=self.serve,args=(server,lane),name="shared-score",daemon=True)
            self.handlers.append(thread)
            thread.start()

    def specs(self):
        return [(peer,self.mode,os.getenv("TP4_SCORE_SHADOW")=="1",lane,bool(self.sample_limit))
                for lane,peer in enumerate(self.peers)]

    @torch.inference_mode()
    def serve(self, conn, lane):
        try:
            with conn:
                last = 0
                while raw := conn.recv_bytes(LIMIT):
                    arrival = perf_counter_ns()
                    code,serial,table,index,groups = unpack(bytearray(raw))
                    if serial!=last+1:
                        raise ValueError("noncontiguous score identity")
                    last = serial
                    name = TAGS[code]
                    with self.stats_lock:
                        self.outstanding += 1
                        self.peak = max(self.peak,self.outstanding)
                    with self.workers:
                        begin, cpu = perf_counter_ns(), thread_time_ns()
                        prediction = self.nets[name](torch.from_numpy(table),torch.from_numpy(index),groups)
                        raw_prediction = prediction.numpy().tobytes()
                        compute, finish = thread_time_ns()-cpu, perf_counter_ns()
                    response = REPLY.pack(code,serial)+raw_prediction
                    conn.send_bytes(response)
                    with self.stats_lock:
                        self.outstanding -= 1
                        counts = self.counts[name]
                        counts.update(requests=1, candidates=len(index), request_bytes=len(raw), response_bytes=len(response), cpu_ns=compute)
                        observed = self.latencies[name]
                        if len(observed["queue"])<MAX_SAMPLES:
                            for metric,t in zip(observed,(begin-arrival,finish-begin,perf_counter_ns()-arrival),strict=True):
                                observed[metric].append(t)
                        if self.sample_n[name]<self.sample_limit:
                            sample = self.sample_n[name]
                            self.sample_n[name] += 1
                            area = output()/"score-tensors"
                            (area/f"{name}-{sample:04}.packet").write_bytes(raw)
                            (area/f"{name}-{sample:04}.fp32").write_bytes(raw_prediction)
                            self.samples.append(dict(model=name,sample=sample,lane=lane,serial=serial,arrival_ns=arrival-self.start))
        except Exception as error:
            self.errors.append(str(error))

    def close(self):
        for peer in self.peers:
            peer.close()
        for thread in self.handlers:
            thread.join(5)
        def describe(hist):
            return dict(observations=len(hist),milliseconds=[float(v)/1e6 for v in np.quantile(hist,[.5,.95,.99])]) if hist else None
        receipt = dict(mode=self.mode,models=self.counts, latencies={model:{k:describe(v) for k,v in sets.items()}
                       for model,sets in self.latencies.items()},active=sum(t.is_alive() for t in self.handlers),
                       outstanding=self.outstanding,peak=self.peak,wall_ns=perf_counter_ns()-self.start,errors=self.errors)
        save(output()/"score-service.json",receipt)
        if self.sample_limit:
            save(output()/"score-tensors"/"schedule.json", sorted(self.samples,key=lambda x:x["arrival_ns"]))
        if receipt["active"] or self.errors or self.outstanding:
            raise RuntimeError("score service did not drain cleanly")


class Client:
    def __init__(self, spec):
        self.conn, self.mode, self.shadow, lane, capture = spec
        self.sequence = 0
        self.context=(output()/f"score-context-{lane:02}.jsonl").open("xb", buffering=0) if capture else None
        self.in_menu=False
        self.reset()

    def reset(self):
        self.metrics = Counter()

    def forward(self, code, table, idx, groups, reference=None):
        began = perf_counter_ns()
        raw_size = table.numel()*4 + idx.numel()*4 + HEADER.size
        if self.mode=="compact":
            rows,index = compact(table,idx)
        else:
            rows,index = table.numpy(),idx.numpy()
        self.sequence += 1
        ident = self.sequence
        request = encode(code,ident,rows,index,groups)
        encoded = perf_counter_ns()
        self.conn.send_bytes(request)
        if not self.conn.poll(WAIT_S):
            raise TimeoutError("score request did not complete")
        packet = bytearray(self.conn.recv_bytes(LIMIT))
        if len(packet)!=REPLY.size+4*len(idx) or REPLY.unpack_from(packet)!=(code,ident):
            raise ValueError("mismatched evaluator reply")
        raw = np.frombuffer(packet,"<f4",offset=REPLY.size)
        self.metrics.update(menus=1,raw_bytes=raw_size,request_bytes=len(request),reply_bytes=len(packet),
                            packing_ns=encoded-began,roundtrip_ns=perf_counter_ns()-encoded,
                            **{TAGS[code]+"_menus":1})
        if self.shadow:
            expected = reference(table,idx,groups).numpy().tobytes()
            if expected!=raw.tobytes():
                path=output()/f"score-first-difference-{os.getpid()}"
                path.with_suffix(".packet").write_bytes(request)
                save(path.with_suffix(".json"),dict(model=TAGS[code],reference=np.frombuffer(expected,"<f4").tolist(),actual=raw.tolist()))
                raise RuntimeError("exact score shadow differed at a public menu")
        return torch.from_numpy(raw)

    def close(self):
        try:
            self.conn.send_bytes(b"")
        finally:
            self.conn.close()
            if self.context is not None:
                self.context.close()


def attach(lanes, spec):
    client = Client(spec)
    for code,name in enumerate(TAGS):
        lane = lanes[name]
        reference = lane.reference_forward if client.shadow else None
        def forward(table, indices, groups, code=code, lane=lane, reference=reference):
            tick = perf_counter_ns()
            result = client.forward(code,table,indices,groups,reference)
            lane.clock["service_roundtrip_ns"] += perf_counter_ns()-tick
            return result
        lane.sc.model = lane.sc.original.model = forward
        lane.reference_forward = None
        if client.context is not None:
            base_values=lane.sc.values
            base_score=lane.score

            def values(boards,deck,base=base_values,name=name):
                begin=client.sequence
                predicted=base(boards,deck)
                if client.sequence!=begin:
                    assert client.sequence==begin+1
                    ends=[(float(board["hp"]),board.get("terminal") is True) for board in boards]
                    facts=dict(serial=client.sequence,model=name,ends=ends,values=predicted,
                               kind="search_menu" if client.in_menu else "continuation")
                    client.context.write(j.dumps(facts)+b"\n")
                return predicted

            def score(query,base=base_score):
                client.in_menu=True
                try:
                    return base(query)
                finally:
                    client.in_menu=False

            lane.sc.values=values
            lane.score=score
    return client
