"""One bounded writer per FULL producer, with explicit admission and drain."""
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import gzip
from time import perf_counter_ns, thread_time_ns

BYTE_LIMIT=32<<20


class Publisher:
    def __init__(self, ledger, serialize, publish, capacity):
        if not 1 <= capacity <= 8:
            raise ValueError("queue capacity must be 1–8")
        self.ledger=ledger
        self.serialize=serialize
        self.publish=publish
        self.capacity=capacity
        self.pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix="full-publish")
        self.queued=deque()
        self.inflight_bytes=0
        self.closed=False
        self.failure=None
        self.stats=dict(capacity=capacity,submitted=0,committed=0,peak_depth=0,peak_bytes=0,
                        backpressure=0,backpressure_ns=0,drain_ns=0,oversized_sync=0)

    def _write(self, row, path, raw, queued):
        if self.failure is not None:
            raise RuntimeError("publication lane already failed") from self.failure
        try:
            t0=perf_counter_ns()
            cpu0=thread_time_ns()
            compressed=gzip.compress(raw,compresslevel=1,mtime=0)
            t1=perf_counter_ns()
            file,fresh=self.publish(path,compressed,row["digest"])
            if not fresh:
                raise ValueError("duplicate evidence identity is already committed")
            t2=perf_counter_ns()
            writer_cpu=thread_time_ns()-cpu0
            row["end"]=t2
            row["file"]=file
            row["stages"].update(compress=t1-t0,publish=t2-t1)
            row["writer"]=dict(cpu_ns=writer_cpu,queue_ns=t0-queued,latency_ns=t2-queued,raw_bytes=len(raw))
            row["host_cpu_cycles"][0]+=writer_cpu
            receipt=self.serialize(row)+b"\n"
            if self.ledger.write(receipt)!=len(receipt):
                raise OSError("incomplete publication receipt")
        except Exception as error:
            self.failure=error
            raise

    def _complete(self):
        future,length=self.queued.popleft()
        future.result()
        self.inflight_bytes-=length
        self.stats["committed"]+=1

    def submit(self,row,path,raw):
        if self.closed:
            raise RuntimeError("publisher is closed")
        while self.queued and self.queued[0][0].done():
            self._complete()
        if len(raw)>BYTE_LIMIT:
            self.drain()
            self._write(row,path,raw,perf_counter_ns())
            self.stats["oversized_sync"]+=1
            self.stats["submitted"]+=1
            self.stats["committed"]+=1
            return
        if len(self.queued)>=self.capacity or self.inflight_bytes+len(raw)>BYTE_LIMIT:
            self.stats["backpressure"]+=1
            start=perf_counter_ns()
            while len(self.queued)>=self.capacity or self.inflight_bytes+len(raw)>BYTE_LIMIT:
                self._complete()
            self.stats["backpressure_ns"]+=perf_counter_ns()-start
        admitted=perf_counter_ns()
        self.queued.append((self.pool.submit(self._write,row,path,raw,admitted),len(raw)))
        self.inflight_bytes+=len(raw)
        self.stats["submitted"]+=1
        self.stats["peak_depth"]=max(self.stats["peak_depth"],len(self.queued))
        self.stats["peak_bytes"]=max(self.stats["peak_bytes"],self.inflight_bytes)

    def drain(self):
        start=perf_counter_ns()
        try:
            while self.queued:
                self._complete()
        finally:
            self.stats["drain_ns"]+=perf_counter_ns()-start

    def close(self):
        if not self.closed:
            try:
                self.drain()
            finally:
                self.pool.shutdown(wait=True)
                self.closed=True
