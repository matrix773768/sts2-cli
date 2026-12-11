"""Bounded collection, scoring, verification, and publication for one host route."""
from collections import Counter, deque
from copy import copy
from hashlib import blake2s
from pathlib import Path
from queue import Empty, Full, Queue
from threading import Event, Thread
from time import perf_counter_ns as clock, thread_time_ns
import os
import sys

from bench import ARM, Standard, combined, p, query_for
from client import Client
from monitoring import affinity_mask, close as close_handle, open_process, own_account
from stability_entry import disk_admits, open_pin, output, save
from tp5_wire import Slots, Wire

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.with_name("throughput-3")))
from host_pipeline import HostStudy

TRACE_LIMIT=768
SHARED_ROWS_LIMIT=48


class LaneView:
    def __init__(self, lane):
        self.original=lane
        self.clock=Counter()

    def __getattr__(self, key):
        return getattr(self.original,key)


class ScoreTrace:
    """Capture bounded real score calls without adding a new numerical path."""
    def __init__(self, lanes, stream):
        self.stream=stream
        self.task=None
        self.remaining=TRACE_LIMIT
        for model,lane in lanes.items():
            lane.clock=Counter()
            original=lane.sc.model.forward
            def forward(table, indices, groups, *, model=model, operation=original):
                task=self.task
                wall,cpu=clock(),thread_time_ns()
                values=operation(table,indices,groups)
                elapsed=clock()-wall
                cpu_used=thread_time_ns()-cpu
                task.score_ns[model]+=cpu_used
                task.forward_calls[model]+=1
                if self.stream is not None and self.remaining and task.phase is not None:
                    self.remaining-=1
                    active=sorted(set(indices.flatten().tolist()))
                    row_hashes=None
                    if self.remaining>=TRACE_LIMIT-SHARED_ROWS_LIMIT:
                        features=table.detach().numpy()
                        row_hashes=[blake2s(features[index].tobytes(),digest_size=12).hexdigest()
                                    for index in active if 0<=index<len(features)]
                    row=dict(case=task.case["id"], id=task.identity,binding=task.binding,
                             sequence=task.sequence,model=model,ready=wall,wire_arrival=task.wire_arrival,
                             root_kind=task.kind,candidates=int(indices.shape[0]),groups=groups,
                             bytes=table.numel()*table.element_size()+indices.numel()*indices.element_size(),
                             input_rows=int(table.shape[0]),distinct_indices=len(active),forward_ns=elapsed,cpu_ns=cpu_used,
                             sampled_row_hashes=row_hashes)
                    self.stream.write(p.orjson.dumps(row)+b"\n")
                return values
            lane.sc.model.forward=forward


class Task:
    def __init__(self, lab, case, profile, phase):
        self.start=clock()
        begin=thread_time_ns()
        self.case,self.phase=case,phase
        self.seed=case["menu"]["seed"]
        self.query=query_for(case)
        self.views={key:LaneView(lane) for key,lane in lab.lanes.items()}
        session=copy(lab)
        session.lanes=self.views
        job=p.full(self.seed,infer=True,extended=True,outer_query=self.query,act2_chance=True)
        if profile:
            job=job|{"perf21_search":True}
        self.exchange=session.begin_exchange(job,ARM)
        self.request,self.score,self.extra,self.counts=next(self.exchange)
        self.host_cpu=thread_time_ns()-begin
        self.score_ns=Counter()
        self.forward_calls=Counter()
        self.waiting_ns=0
        self.evaluating_ns=0
        self.menus=[]
        self.sequence=0

    def question(self, raw, received, wire, recorder):
        started,cpu=clock(),thread_time_ns()
        self.waiting_ns+=started-received
        message=p.orjson.loads(raw)
        self.counts["request_bytes"]+=len(raw)
        if "fast1_cards" in message:
            from row_fast import host_cards
            host_cards(message)
        self.wire_arrival=received
        self.kind=("menu" if "c_menu" in message else "C_flush" if "first_quotes" in message else "key_or_other")
        clocks={key:view.original.clock for key,view in self.views.items()}
        for view in self.views.values():
            view.original.clock=view.clock
        recorder.task=self
        try:
            if "c_menu" in message:
                answer,values=self.score(message)
                self.menus.append((message["c_menu"],answer,values))
            else:
                answer=self.extra(message)
        finally:
            recorder.task=None
            for key,old in clocks.items():
                self.views[key].original.clock=old
        payload=p.orjson.dumps(answer)
        self.evaluating_ns+=clock()-started
        wire.send("R",self.identity,self.sequence,payload)
        self.counts["reply_bytes"]+=len(payload)
        self.host_cpu+=thread_time_ns()-cpu

    def finish(self, raw):
        began=thread_time_ns()
        final=p.orjson.loads(raw)
        world=final["episode"]
        self.counts["episode_bytes"]+=len(raw)
        logged=(entry for entry in world["search_log"] if "chosen" in entry or "score_only" in entry)
        for entry,(options,answer,values) in zip(logged,self.menus,strict=True):
            if entry.pop("fast1_echoed_options",False):
                entry["options"]=options
            else:
                assert entry["options"]==options
            assert len(entry["options"])==len(values)==entry["count"]
            assert answer==entry.get("chosen",entry.get("score_only"))
        try:
            self.exchange.send((world,self.menus,[]))
        except StopIteration as done:
            self.world,self.data=done.value
        else:
            raise RuntimeError("route requested another collector exchange")
        self.metrics=final["metrics"]
        self.collected=clock()
        self.host_cpu+=thread_time_ns()-began
        self.menus.clear()
        self.score=self.extra=self.exchange=self.views=None


def prove(lab, client, host, task, historical, publisher):
    case,phase=task.case,task.phase
    proof_start,cpu=clock(),thread_time_ns()
    initial=own_account(client.proc._handle) if client.proc else (0,0)
    client.receipts.clear()
    proof=combined(lab,client,task.seed,task.query,task.world,task.data,Counter())
    verified=clock()
    stamps=list(client.receipts)
    assert 1+proof["short_verified"]==sum(r["host"]["jobs"] for r in stamps)
    digest=host.digest(case,proof)
    if phase is None:
        return
    if digest!=historical[case["id"]]:
        save(output()/f"first-difference-{case['id']}.json.gz",
             dict(expected=historical[case["id"]],actual=digest,proof=proof))
        raise RuntimeError(f"frozen FULL mismatch on case {case['id']}")
    before_serialize=clock()
    raw=p.orjson.dumps(dict(proof=proof,meters=stamps,digest=digest))
    serialized=clock()
    verifier=own_account(client.proc._handle)
    path=output()/f"p{phase:02}-{case['id']:05}.json.gz"
    waits=dict(native_queue_ns=task.submitted-task.start,host_request_queue_ns=task.waiting_ns,
               host_request_service_ns=task.evaluating_ns,proof_admission_ns=task.enqueued-task.collected,
               proof_queue_ns=proof_start-task.enqueued,proof_service_ns=verified-proof_start,
               score_cpu_ns=dict(task.score_ns),score_calls=dict(task.forward_calls),
               identity=task.identity,binding=task.binding,requests=task.sequence)
    row=dict(id=case["id"],mode="S",phase=phase,act=case["act"],tier=case["tier"],start=task.start,
             collected=task.collected,verified=verified,end=serialized,digest=digest,
             short=proof["short_verified"],o96_ns=sum(q["generation_ns"] for q in task.world["search_log"]),
             o96_roots=len(task.world["search_log"]),
             stages=dict(native=task.collected-task.start,proof=verified-task.collected,digest=before_serialize-verified,
                         serialize=serialized-before_serialize,compress=0,publish=0),
             collector_cpu_cycles=[task.metrics["cpu_ns"],None],
             verifier_cpu_cycles=[b-a if a is not None and b is not None and b>=a else None
                                  for a,b in zip(initial,verifier,strict=True)],
             host_cpu_cycles=[task.host_cpu+thread_time_ns()-cpu,None],
             pool=dict(task.metrics,host={k:task.counts[k] for k in ("request_bytes","reply_bytes","episode_bytes")}),
             unified=waits,source_steps=sum(m.get("native",{}).get("source_prefix_steps",0) for m in stamps),
             ancestor_hits=sum(m.get("native",{}).get("ancestor_hits",0) for m in stamps),
             **({"o96_profile":task.world["perf21_search"],"score_profile":task.data["host"]["C_score"]}
                if "perf21_search" in task.world else {}))
    publisher.submit(row,path,raw)


class ProofQueue:
    def __init__(self, lab, client, host, historical, publisher):
        self.queue=Queue(maxsize=2)
        self.done=0
        self.peak=0
        self.error=None
        self.canceled=Event()
        self.thread=Thread(target=self.work,args=(lab,client,host,historical,publisher),
                           daemon=True,name="independent-full")
        self.thread.start()

    def work(self,lab,client,host,historical,publisher):
        try:
            while not self.canceled.is_set():
                try:
                    task=self.queue.get(timeout=.05)
                except Empty:
                    continue
                if task is None or self.canceled.is_set():
                    break
                prove(lab,client,host,task,historical,publisher)
                self.done+=1
        except Exception as error:
            self.error=error

    def check(self):
        if self.error:
            raise RuntimeError("independent proof stage failed") from self.error

    def try_put(self,task):
        self.check()
        task.enqueued=clock()
        try:
            self.queue.put_nowait(task)
        except Full:
            return False
        self.peak=max(self.peak,self.queue.qsize())
        return True

    def close(self):
        while True:
            self.check()
            try:
                self.queue.put(None,timeout=.05)
                break
            except Full:
                pass
        self.thread.join()
        self.check()

    def abort(self):
        self.canceled.set()
        self.thread.join()


class Scheduler:
    def __init__(self, wire, quota, lab, recorder, profile):
        self.wire,self.lab,self.recorder=wire,lab,recorder
        self.slots=Slots(quota)
        self.quota,self.profile=quota,profile
        self.peak,self.peak_pending=0,0
        self.backpressure=0

    def run(self,cases,phase,downstream,probe=None,probe_period=None):
        live=self.slots.live
        pending=deque()
        cases=iter(cases)
        total=0
        next_case=next(cases,None)
        next_probe=clock()+(probe_period or 0)
        while live or pending or next_case is not None:
            if downstream:
                downstream.check()
            while pending:
                if downstream is None:
                    yield pending.popleft()
                elif downstream.try_put(pending[0]):
                    pending.popleft()
                else:
                    self.backpressure+=1
                    break
            while next_case is not None and len(live)+len(pending)<self.quota:
                if phase is not None and not disk_admits():
                    next_case=None
                    break
                if probe and clock()>=next_probe:
                    if live:
                        break
                    probe.sample("during",phase)
                    next_probe=clock()+probe_period
                task=Task(self.lab,next_case,self.profile,phase)
                task.identity=self.wire.next_identity()
                task.binding=self.slots.add(task.identity,task)
                task.submitted=clock()
                self.wire.send("S",task.identity,0,p.orjson.dumps(task.request))
                total+=1
                self.peak=max(self.peak,len(live))
                next_case=next(cases,None)
            if not live and not pending:
                break
            try:
                packet=self.wire.incoming.get(timeout=.01 if pending or not live else 30.0)
            except Empty:
                if live and not pending:
                    raise TimeoutError("native collector did not respond")
                continue
            if isinstance(packet,Exception):
                raise packet
            kind,identity,sequence,raw,received=packet
            task=self.slots.match(identity,sequence,kind)
            if kind==b"Q":
                task.question(raw,received,self.wire,self.recorder)
            elif kind==b"D":
                task.finish(raw)
                pending.append(self.slots.release(identity))
                self.peak_pending=max(self.peak_pending,len(pending))
            else:
                raise RuntimeError("unexpected cancellation of admitted production state")
        return total


def run_lane(task, take_cases, sync, cursor):
    from guard import cpu as job_cpu
    (number,work,warm,refs,arms,historical,core,probe_on,_,period,profile,host_mode,spec,_,_,unified)=task
    quota,trace=unified
    assert arms=="S" and core=="default" and host_mode=="D" and spec[0]=="direct-blocking"
    home=output()/"tmp"/f"lane-{number:02}"
    home.mkdir()
    lab=Standard(home,open_pin(refs["binary"]),open_pin(refs["proof"]))
    host=HostStudy("D",lab)
    idle=lab.check
    idle.close()
    client=Client(open_pin(refs["candidate"]),"tp1-pipe")
    client.compact=True
    client.profile=True
    lab.check=client
    wire=Wire(spec[1],quota)
    shared=open_process(0x1000,False,wire.pid)
    assert shared
    probe=None
    publisher=None
    stream=(output()/f"requests-{number:02}.jsonl").open("xb") if trace else None
    try:
        if probe_on and number==0:
            from probes import Probe
            path=output()/"tmp"/"probes"
            path.mkdir()
            probe=Probe(path,affinity_mask())
        recorder=ScoreTrace(lab.lanes,stream)
        scheduler=Scheduler(wire,quota,lab,recorder,profile)
        if not disk_admits():
            raise RuntimeError("storage guard refused warmup")
        (task_warm,)=scheduler.run([warm],None,None)
        prove(lab,client,host,task_warm,historical,None)
        if probe:
            probe.sample("before",0)
        del task_warm
        mask=affinity_mask()
        def worker_masks():
            result={"host":(os.getpid(),affinity_mask()),"collector":(wire.pid,affinity_mask(shared)),
                    "verifier":(client.proc.pid,affinity_mask(client.proc._handle))}
            assert all(m==mask for _,m in result.values())
            return result
        affinity=worker_masks()
        sync.wait(timeout=240)
        if number==0:
            cursor.value=0
        sync.wait(timeout=240)
        begin,cpu_begin=clock(),job_cpu()
        collector_begin=own_account(shared)
        client.window=8
        with (output()/f"lane-{number:02}.jsonl").open("xb",buffering=0) as ledger:
            publisher=host.publisher(ledger)
            proof=ProofQueue(lab,client,host,historical,publisher)
            scheduler=Scheduler(wire,quota,lab,recorder,profile)
            # Whole-ancestor cohort ownership remains with this proof lane.
            try:
                execute=scheduler.run(take_cases(work),0,proof,probe,period)
                try:
                    next(execute)
                except StopIteration as done:
                    total=done.value
                else:
                    raise RuntimeError("production terminal bypassed the proof queue")
                proof.close()
            except BaseException:
                try:
                    proof.abort()
                finally:
                    publisher.close()
                raise
            publish_start=clock()
            publisher.close()
            finish=clock()
            assert total==proof.done==publisher.stats["committed"]
        result=dict(start=begin,end=finish,job_begin=cpu_begin,job_end=job_cpu(),complete=total,
                    verifier_memory=client.memory(),mask=mask,affinity_start=affinity,affinity_end=worker_masks(),
                    collector_begin=collector_begin,collector_end=own_account(shared),
                    publisher=publisher.stats,unified=dict(quota=quota,peak_live=scheduler.peak,
                       peak_terminal_pending=scheduler.peak_pending,peak_proof_queue=proof.peak,
                       proof_backpressure_polls=scheduler.backpressure,final_publish_drain_ns=finish-publish_start))
        sync.wait(timeout=240)
        if probe and disk_admits():
            probe.sample("after",0)
        print(f"unified lane={number} FULL={total} quota={quota} max_live={scheduler.peak}",flush=True)
        return [result]
    except BaseException:
        sync.abort()
        raise
    finally:
        if stream is not None:
            stream.close()
        wire.close()
        close_handle(shared)
        if publisher is not None:
            publisher.close()
        if probe is not None:
            probe.close()
        client.close()
        lab.check=idle
        lab.close()
