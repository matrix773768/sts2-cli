"""Research-only host profiling and evidence handling for S/FULL."""
from collections import Counter
from contextlib import contextmanager
from functools import lru_cache
import gc
import gzip
from hashlib import sha256
import importlib.util
import os
from pathlib import Path
import sys
from time import perf_counter_ns, thread_time_ns
from uuid import uuid4

import bench
import client as protocol
import pipeline
import runtime20
from stability_entry import ASSET, open_pin, read
from publisher import Publisher


_legacy_project = bench.without_times


@lru_cache(maxsize=4096)
def omit(key):
    return key.endswith(("_ns","_s","_us")) or key in {"seconds","timing","native_profile"}


def project_python(value):
    """Share unmodified subtrees until canonical serialization completes."""
    kind=type(value)
    if kind is dict:
        result=None
        for key, child in value.items():
            if omit(key):
                if result is None:
                    result=value.copy()
                del result[key]
            else:
                projected=project_python(child) if type(child) in (dict,list) else child
                if projected is not child:
                    if result is None:
                        result=value.copy()
                    result[key]=projected
        return value if result is None else result
    if kind is list:
        result=None
        for i, child in enumerate(value):
            projected=project_python(child) if type(child) in (dict,list) else child
            if projected is not child:
                if result is None:
                    result=value.copy()
                result[i]=projected
        return value if result is None else result
    return value


def load_projector(artifact):
    if sys.implementation.name!="cpython" or sys.version_info[:2]!=(3,10) or sys.maxsize<=2**32:
        raise RuntimeError("the frozen FULL projector requires CPython 3.10 x64")
    binary=open_pin(read(Path(artifact))["binary"])
    spec=importlib.util.spec_from_file_location("tp3_native",binary)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def legacy_digest(proof):
    data=_legacy_project({key:proof[key] for key in bench.CORE})
    return sha256(bench.p.orjson.dumps(data,option=bench.p.orjson.OPT_SORT_KEYS)).hexdigest()


def publish_verified(path, body, fingerprint):
    if path.exists():
        item=bench.read(path)
        fresh=bench.p.orjson.loads(gzip.decompress(body))
        existing_proof=item["proof"]
        if (item["digest"]!=fingerprint or legacy_digest(existing_proof)!=fingerprint or
                any(existing_proof[k]!=fresh["proof"][k] for k in ("seed","arm","query","verified"))):
            raise ValueError("conflicting evidence at an existing case identity")
        return bench.pin(path),False
    encoded=sha256(body).hexdigest()
    temporary=path.with_suffix(path.suffix+f".{uuid4().hex}.writing")
    with temporary.open("xb") as out:
        if out.write(body)!=len(body):
            raise OSError("incomplete compressed evidence")
    # Exclusive case ownership and non-replacing rename prevent a late writer
    # from clobbering evidence. The final independent sweep rereads and verifies it.
    temporary.rename(path)
    return dict(path=path.relative_to(ASSET).as_posix(),sha256=encoded,bytes=len(body)),True


class _TimedJSON:
    def __init__(self, original, profile, namespace):
        self.original, self.profile, self.namespace = original, profile, namespace

    def __getattr__(self, key):
        return getattr(self.original, key)

    def loads(self, payload, *args, **kwargs):
        stage = self.namespace+"_parse"
        self.profile.counts[stage+"_bytes"] += len(payload)
        with self.profile.part(stage):
            return self.original.loads(payload,*args,**kwargs)

    def dumps(self, value, *args, **kwargs):
        stage = self.namespace+"_serialize"
        with self.profile.part(stage):
            raw = self.original.dumps(value,*args,**kwargs)
        self.profile.counts[stage+"_bytes"] += len(raw)
        return raw


class _TimedPipe:
    def __init__(self, pipe, profile, role):
        self.pipe, self.profile, self.role = pipe, profile, role

    def __getattr__(self, key):
        return getattr(self.pipe,key)

    def read(self, *args):
        with self.profile.part(self.role+"_read"):
            return self.pipe.read(*args)

    def readline(self, *args):
        with self.profile.part(self.role+"_read"):
            return self.pipe.readline(*args)

    def write(self, *args):
        with self.profile.part(self.role+"_write"):
            return self.pipe.write(*args)

    def flush(self):
        with self.profile.part(self.role+"_write"):
            return self.pipe.flush()


class Profile:
    """CPU and elapsed spans are exclusive within the battle worker thread."""
    def __init__(self, lab):
        self.cpu, self.wall, self.counts = Counter(), Counter(), Counter()
        self.stack=[]
        self.gc_start=None
        gc.callbacks.append(self.garbage)
        pipeline.j=_TimedJSON(pipeline.j,self,"collector_json")
        protocol.JSON=_TimedJSON(protocol.JSON,self,"proof_json")
        self.wrap(bench,"proof_jobs","proof_preassemble")
        self.wrap(runtime20,"proof_job","proof_short_jobs_inside_verifier")
        self.wrap(runtime20,"crosscheck_query","entry_check")
        self.wrap(lab.audit,"verify","short_audit_validation")
        verify_module=__import__(lab.audit.verify.__module__,fromlist=["digest"])
        if hasattr(verify_module,"digest"):
            self.wrap(verify_module,"digest","short_proof_digest")
        self.wrap(protocol,"request","proof_request_build")
        self.wrap(protocol,"request_frame","proof_request_hash_frame")
        self.wrap(protocol,"sha256","proof_wire_hash")
        self.wrap(bench,"without_times","project_semantics")
        self.wrap(bench,"pin","reopen_file_and_hash")
        self.wrap(bench.rank_native,"equal","check_frozen_inventory")
        for name, lane in lab.lanes.items():
            self.wrap(lane,"score",name+"_candidate_selection")
            self.wrap(lane.sc,"values",name+"_features_pack_readout")
            self.wrap(lane.sc.model,"forward",name+"_forward")
        self.wrap(pipeline.MenuRows,"encode","board_features")
        self.wrap(pipeline.MenuRows,"materialize","materialize_features")

        native=lab.lab.run

        def measured_native(job, score, outer, counts, **kwargs):
            self.wrap_pipes(lab.lab.proc,"collector_pipe")
            def evaluate(message):
                with self.part("online_menu_and_B"):
                    return score(message)
            def respond(message):
                label=("online_C_prices" if "first_quotes" in message else "online_C_offer" if "first_offer" in message
                       else "online_B_key" if "chance_key_request" in message else "online_other")
                with self.part(label):
                    return outer(message)
            with self.part("collector_bridge_other"):
                return native(job,evaluate,respond,counts,**kwargs)

        lab.lab.run=measured_native

    def wrap_pipes(self, proc, prefix):
        if proc is not None and not isinstance(proc.stdin,_TimedPipe):
            proc.stdin=_TimedPipe(proc.stdin,self,prefix)
            proc.stdout=_TimedPipe(proc.stdout,self,prefix)

    def proof_client(self, client):
        start=client.start
        def timed_start():
            start()
            self.wrap_pipes(client.proc,"proof_pipe")
        client.start=timed_start
        self.wrap(client,"check","proof_rpc_other")

    @contextmanager
    def part(self, key):
        started, cpu=perf_counter_ns(),thread_time_ns()
        entry=[0,0,key]
        self.stack.append(entry)
        try:
            yield
        finally:
            dc=thread_time_ns()-cpu
            dw=perf_counter_ns()-started
            self.cpu[key]+=dc-entry[0]
            self.wall[key]+=dw-entry[1]
            self.counts[key]+=1
            self.stack.pop()
            if self.stack:
                self.stack[-1][0]+=dc
                self.stack[-1][1]+=dw

    def wrap(self, owner, name, label):
        original=getattr(owner,name)
        def wrapped(*args,**kwargs):
            with self.part(label):
                return original(*args,**kwargs)
        wrapped.__module__=original.__module__
        setattr(owner,name,wrapped)

    def garbage(self, phase, info):
        if phase=="start":
            self.gc_start=(thread_time_ns(),perf_counter_ns(),self.stack[-1][2] if self.stack else "outside")
        elif self.gc_start:
            cpu,wall,label=self.gc_start
            self.counts["gc_events"]+=1
            self.counts["gc_cpu_ns"]+=thread_time_ns()-cpu
            self.counts["gc_cpu_in_"+label]+=thread_time_ns()-cpu
            self.counts["gc_wall_ns"]+=perf_counter_ns()-wall
            self.gc_start=None

    def begin(self):
        assert not self.stack
        self.cpu.clear()
        self.wall.clear()
        self.counts.clear()
        self.started=thread_time_ns()

    def snapshot(self):
        assert not self.stack
        return dict(cpu=dict(self.cpu),wall=dict(self.wall),ops=dict(self.counts),thread_total_ns=thread_time_ns()-self.started)


class HostStudy:
    def __init__(self, mode, lab):
        self.mode=mode
        self.asynchronous=mode in ("D","E")
        if mode=="B":
            bench.without_times=project_python
        elif mode in ("C","D","E","F","Q"):
            bench.without_times=load_projector(os.environ["TP3_PROJECTOR"]).project
        self.profile=Profile(lab) if mode in ("P","Q") else None
        if mode=="F":
            from scorer_reuse import install
            install(lab.lanes,os.environ.get("TP3_EVAL_SHADOW")=="1")

    def configure(self, client):
        if self.profile:
            self.profile.proof_client(client)

    def digest(self, case, proof):
        if not self.profile:
            return bench.validated(case,proof)
        with self.profile.part("validate_and_digest_other"):
            return bench.validated(case,proof)

    def do(self, stage, function, *args, **kwargs):
        if not self.profile:
            return function(*args,**kwargs)
        with self.profile.part(stage):
            return function(*args,**kwargs)

    def publish(self, path, body, fingerprint):
        if self.mode=="P":
            return self.do("atomic_evidence_write",bench.publish,path,body,fingerprint)
        return self.do("atomic_evidence_write",publish_verified,path,body,fingerprint)

    def publisher(self, ledger):
        if self.asynchronous:
            return Publisher(ledger,bench.p.orjson.dumps,publish_verified,int(os.environ["TP3_QUEUE"]))
        return None

    def snapshot(self, raw, body, stamps, online):
        self.profile.counts.update(evidence_json_bytes=len(raw),evidence_gzip_bytes=len(body),
            proof_request_pipe_bytes=sum(x["host"]["request_pipe_bytes"] for x in stamps),
            proof_response_pipe_bytes=sum(x["host"]["response_pipe_bytes"] for x in stamps),
            collector_request_pipe_bytes=online.get("request_bytes",0),collector_reply_pipe_bytes=online.get("reply_bytes",0),
            collector_episode_bytes=online.get("episode_bytes",0))
        return self.profile.snapshot()
