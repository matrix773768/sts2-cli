"""Natural trajectories using TP8's frozen O96 and ACT2's independent FULL verifier."""
import os
import sys
from multiprocessing.util import Finalize
from time import perf_counter
from traceback import format_exc
import torch

from rl_backend import HERE, JOB, open_pin, pin, read, save
sys.path.insert(0, str(HERE.with_name("throughput-8")))
from tp8_natural_run import Lab, BoundaryReplay, check_search, write_gzip, p
from act2_proof import actual_tape
from rl_policy import ActorCritic, decide
from rl_ledger import ledger
from rl_metrics import policy_totals

LIVE = None
SPEC = None


def request_for(world, row):
    return dict(public=row["ov_pre"],nodes=world["maps"][row["pre"]["map"]],decision=row["ov"],
                legal=row["menu"],mask=row["mask"],step=row["step"])


class StudyLab(Lab):
    def begin_exchange(self, job, arm, **kwargs):
        return super().begin_exchange(dict(job,outer_rl=True),arm,**kwargs)

    def controller(self, label, scope, readout):
        return lambda request: decide(self.model_rl, request, self.seed_rl, self.identity_rl, self.mode_rl)

    def verify_outside(self, seed, world, scope, *, act2=False):
        # ACT2-0 restricted its actor to Act I. This opt-in collector dispatches both.
        responses = super().verify_outside(seed,world,scope,act2=False)
        expected = {row["step"] for row in world["rows"] if scope!="off" and row["ov"]["kind"]!="fixed"}
        assert responses.keys()==expected
        for row in world["rows"]:
            if row["step"] in responses:
                _,again = decide(self.model_rl,request_for(world,row),seed,self.identity_rl,self.mode_rl)
                assert responses[row["step"]] == again and again["choice"]==row["action"]
        return responses


def close():
    global LIVE
    if LIVE:
        lab,LIVE=LIVE,None
        lab.close()


def initialize(spec):
    global SPEC
    SPEC = spec
    torch.set_num_threads(1)
    Finalize(None,close,exitpriority=100)


def laboratory():
    global LIVE
    if LIVE is None:
        build=read(JOB/"backend.json")
        mode=SPEC["mode"]
        ckpt=SPEC["checkpoint"]
        dest=JOB/"runtime"/SPEC["block"]/str(os.getpid())
        dest.mkdir(parents=True,exist_ok=True)
        LIVE=StudyLab(dest,open_pin(build["legacy" if mode=="legacy" else "collector"]),open_pin(build["proof"]))
        LIVE.boundary_proof.close()
        LIVE.boundary_proof=BoundaryReplay(open_pin(build["boundary"]),True)
        LIVE.model_rl=ActorCritic().eval()
        LIVE.model_rl.load_state_dict(torch.load(open_pin(ckpt),map_location="cpu",weights_only=False)["model"])
        LIVE.identity_rl=ckpt["sha256"]
        LIVE.mode_rl=mode
    return LIVE


def run(seed):
    folder=JOB/"panels"/SPEC["block"]
    body=folder/f"{seed}.json.gz"
    receipt=folder/f"{seed}.receipt.json"
    if receipt.exists():
        rec=read(receipt)
        assert rec["spec"]==SPEC and open_pin(rec["file"])==body
        return rec
    start=perf_counter()
    record=None
    try:
        lab=laboratory()
        lab.seed_rl=seed
        mode=SPEC["mode"]
        scope="off" if mode in ("legacy","off") else "all"
        record=lab.cross_act(seed,("Outer-RL",scope,"research"),chance=True,match_legacy=False)
        record["result"].pop("world",None)
        assert record["verified"], record.get("error",record["status"])
        world=record["world"]
        if record["status"] in ("Death","Boss2Clear"):
            record["search_proof"]=check_search(record,"o96")
            ds=[r for r in record["model_requests"] if r["reason"] in ("sample","greedy")]
            first=ledger(world,ds)
            independent,=lab.outer_proof.check([p.full(seed,ov_transcript=world["tape"])])
            second=ledger(world,ds,independent["ov_transcript"],actual_tape(lab,seed,world))
            assert first==second, "independent reward transcript"
            record["reward"]=first
            record["reward_replayed"]=True
        record["spec"]=SPEC
        write_gzip(body,record)
        item=dict(seed=seed,spec=SPEC,file=pin(body),status=record["status"],full=True,
            resolved="reward" in record,wall=perf_counter()-start,decision_count=len(record.get("reward",{}).get("transitions",[])),
            proof_s=sum(v for k,v in record["proof"].items() if k.endswith("_s")),
            distribution=policy_totals(record))
        save(receipt,item)
        return item
    except Exception:
        out=folder/f"{seed}.failure-{os.getpid()}.json.gz"
        write_gzip(out,dict(seed=seed,spec=SPEC,error=format_exc(),record=record))
        raise


def initialize_checkpoint():
    target=JOB/"init.pt"
    if not target.exists():
        torch.manual_seed(419617)
        model=ActorCritic()
        temp=target.with_suffix(".writing")
        torch.save(dict(model=model.state_dict(),optimizer=torch.optim.Adam(model.parameters(),lr=.0005).state_dict(),
            rng=torch.get_rng_state(),generation=0,schema=1),temp)
        temp.rename(target)
    return pin(target)
