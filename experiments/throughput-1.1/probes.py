"""Repeat tiny native FULL and JSON workloads with fixed real inputs."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
import gzip
from statistics import median
from time import perf_counter_ns as clock, process_time_ns

from stability_entry import TP0,TP1,open_pin,output,read,save
from bench import ARM,Standard,meters_of,p,query_for,validated
from client import Client
from monitoring import affinity_mask,own_account,pin_lane


SYNC=None


def difference(after,before):
    return [y-x if x is not None and y is not None and y>=x else None for y,x in zip(after,before,strict=True)]


class Probe:
    def __init__(self,home,mask):
        frozen=read(TP0/"panel/panel.json")
        binary=open_pin(read(TP1/"o96-build-v3/artifact.json")["binary"])
        self.lab=Standard(home,binary,open_pin(frozen["proof"]))
        self.original=self.lab.check
        self.original.close()
        self.client=self.lab.check=Client(open_pin(frozen["proof"]),"worker")
        self.client.profile=False
        original=self.lab.lab.run
        self.lab.lab.run=lambda job,*a,**kw:original(job|{"perf21_search":True},*a,**kw)
        self.cases=[]
        for act,tier in ((1,"N"),(2,"Boss")):
            eligible=sorted((r for r in frozen["cases"] if r["act"]==act and r["tier"]==tier),
                            key=lambda r:(r["expected"]["actions"],r["id"]))
            self.cases.append(eligible[len(eligible)//2])
        self.reference=meters_of(read(TP0/"prod6b/result.json"))
        self.inputs=[gzip.decompress((TP0/"prod6b"/f"rep1-{r['id']:03}.json.gz").read_bytes()) for r in self.cases]
        self.mask=mask
        self.file=output()/"probes.jsonl"
        self.native(self.cases[0])
        assert affinity_mask(self.lab.lab.proc._handle)==mask and affinity_mask(self.client.proc._handle)==mask

    def native(self,case):
        seed,query=case["menu"]["seed"],query_for(case)
        self.client.receipts.clear()
        prev1=own_account(self.lab.lab.proc._handle) if self.lab.lab.proc else (0,0)
        prev2=own_account(self.client.proc._handle) if self.client.proc else (0,0)
        timer=clock()
        world,data=self.lab.collect_battle(seed,query,ARM)
        native=clock()-timer
        timer=clock()
        proof=self.lab.prove_battle(seed,query,ARM,world,data)
        proof_ns=clock()-timer
        digest=validated(case,proof)
        assert digest==self.reference[case["id"]]
        assert sum(r["host"]["jobs"] for r in self.client.receipts)==1+proof["short_verified"]
        return dict(case=case["id"],calls=len(world["search_log"]),short=proof["short_verified"],digest=digest,
                    native_ns=native,proof_ns=proof_ns,profile=world["perf21_search"],
                    collector=difference(own_account(self.lab.lab.proc._handle),prev1),
                    verifier=difference(own_account(self.client.proc._handle),prev2))

    def sample(self,position,phase):
        start=clock()
        cpu0=process_time_ns()
        native=[self.native(case) for case in self.cases]
        metrics={"parse_ns":[],"parse_cpu_ns":[],"zip_ns":[],"zip_cpu_ns":[]}
        for raw in self.inputs:
            for _ in range(3):
                begin,cpu=clock(),process_time_ns()
                p.orjson.loads(raw)
                metrics["parse_ns"].append(clock()-begin)
                metrics["parse_cpu_ns"].append(process_time_ns()-cpu)
                begin,cpu=clock(),process_time_ns()
                gzip.compress(raw,compresslevel=1,mtime=0)
                metrics["zip_ns"].append(clock()-begin)
                metrics["zip_cpu_ns"].append(process_time_ns()-cpu)
        row=dict(position=position,phase=phase,start=start,end=clock(),host_cpu_ns=process_time_ns()-cpu0,
                 native=native,mask=self.mask, json={k:median(a) for k,a in metrics.items()},
                 json_sizes=[len(raw) for raw in self.inputs])
        with self.file.open("ab",buffering=0) as out:
            out.write(p.orjson.dumps(row)+b"\n")
        print(f"probe {position} phase={phase} wall={(row['end']-start)/1e9:.3f}",flush=True)
        return row

    def close(self):
        self.client.close()
        self.lab.check=self.original
        self.lab.close()


def init_pair(sync):
    global SYNC
    SYNC=sync


def paired_worker(task):
    core, repeats=task
    home=output()/"tmp"/core
    home.mkdir()
    probe=None
    try:
        probe=Probe(home,pin_lane(core))
        probe.file=output()/f"probe-{core}.jsonl"
        rows=[]
        for i in range(repeats):
            SYNC.wait(timeout=90)
            rows.append(probe.sample(core,i))
        return core,rows
    except BaseException:
        SYNC.abort()
        raise
    finally:
        if probe is not None:
            probe.close()


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--samples",type=int,default=3)
    parser.add_argument("--pair",action="store_true",help="Repeat the same FULL probes on owned pinned P and E processes together")
    args=parser.parse_args()
    requested=args.samples
    assert 1<=requested<=20
    if args.pair:
        from multiprocessing import get_context
        ctx=get_context("spawn")
        with ProcessPoolExecutor(max_workers=2,mp_context=ctx,initializer=init_pair,initargs=(ctx.Barrier(2),)) as pool:
            runs=dict(pool.map(paired_worker,[("p",requested),("e",requested)]))
        assert [[z["digest"] for z in r["native"]] for r in runs["p"]]==[
                [z["digest"] for z in r["native"]] for r in runs["e"]]
        save(output()/"pair.json",runs)
    else:
        probe=Probe(output()/"tmp",affinity_mask())
        try:
            for phase in range(requested):
                probe.sample("isolated",phase)
        finally:
            probe.close()
