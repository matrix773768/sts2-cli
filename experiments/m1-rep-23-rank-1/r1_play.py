"""Paired native B-XL versus opt-in Boss-guarded card choices."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
from time import perf_counter
import os
import sys
import traceback

import numpy as np
import torch

from r1_entry import NATURAL, REPO, ROOT, open_pin, output, pin, read, save
from r1_model import Ability, BOSSES, SCHEMA, choose
from rank_rollout import Natural as Rank0Natural, LEGACY, admit, boss_conversion, summarize
from act2_play import Lab as Act2Lab, without_times
from bv_features import BuildBatch, Codec
from rank_model import context
from rank_native import write_gzip, p

sys.path.append(str(REPO/"experiments/m1-rep-21-perf-1"))
from proof_adapter import NativeBuildProof
from rank_eval import sample_interval

MODES={"identity":tuple(range(4032300000,4032300004)),
       "smoke":tuple(range(4032300900,4032300912)),"natural":NATURAL}
ARTIFACT = None
MODEL = None
LAB = None
GENERATION = 0


def admission(request):
    allowed=admit(request)
    if allowed=="admitted" and request["rank_card"].get("boss") not in BOSSES:
        return "visible_boss_unavailable"
    return allowed


@torch.inference_mode()
def score(request):
    state=request["public"]
    if state["act"]==2:
        state=state | {"region":"HIVE","weak_limit":2}
    identity=BOSSES.index(request["rank_card"]["boss"])
    codec=Codec()
    builds,features,faces=[],[],[]
    for option in request["decision"]["candidates"]:
        after=state | option["projection"]
        builds.append(codec.add_build(after))
        features.append(context(after,after["max"]))
        faces.append(after["deck"][-1]["kind"] if option["id"]!=3 else None)
    data=BuildBatch(tuple(torch.from_numpy(a) for a in codec.build_arrays()))
    hp,logit=MODEL(data.builds(torch.tensor(builds)),torch.tensor(features,dtype=torch.float32),torch.full((4,),identity))
    win=torch.sigmoid(logit)
    assert torch.isfinite(hp).all() and torch.isfinite(win).all()
    return hp.numpy().T,win.numpy(),faces


class Natural(Rank0Natural):
    def __init__(self,path,artifact):
        super().__init__(path,artifact)
        self.inspector=NativeBuildProof(open_pin(artifact["inspector"]),cache=True,meters=False)

    def close(self):
        try:
            self.inspector.close()
        finally:
            super().close()

    def controller(self,label,scope,readout):
        if not self.rank:
            return super().controller(label,scope,readout)

        def decide(request):
            tick=perf_counter()
            base=request["decision"]["base"]
            assert request["decision"]["kind"]=="card"
            reason=admission(request)
            hp,win,faces=[],[],[]
            selected=base
            if reason=="admitted" and MODEL is not None:
                hh,pp,faces=score(request)
                selected=int(choose(hh,pp,np.asarray(base)))
                hp,win=hh.tolist(),pp.tolist()
            return selected,dict(step=request["step"],base=base,choice=selected,kind="card",reason=reason,
                           hp=hp,win=win,faces=faces,seconds=perf_counter()-tick,request=request)

        return decide

    def verify_outside(self,seed,world,scope,*,act2=False):
        if not self.rank:
            return super().verify_outside(seed,world,scope,act2=act2)
        original=self.bridge.requests
        by_step={r["step"]:r for r in original}
        verified,inspect=[],[]
        for row in world["rows"]:
            step=row["step"]
            base=row["ov"]["base"]
            if row["ov"]["kind"]!="card":
                assert row["action"]==base and step not in by_step
                verified.append(dict(step=step,choice=base))
                continue
            receipt=by_step[step]
            req=receipt["request"]
            assert req["public"]==row["ov_pre"] and req["decision"]==row["ov"]
            assert req["rank_card"]["legal"]==row["menu"] and req["rank_card"]["mask"]==row["mask"]
            assert receipt["reason"]==admission(req) and receipt["choice"]==row["action"]
            if receipt["reason"]=="admitted":
                inspect.append(receipt)
                if MODEL is not None:
                    hp,win,faces=score(req)
                    assert hp.tolist()==receipt["hp"] and win.tolist()==receipt["win"] and faces==receipt["faces"]
                    assert row["action"]==int(choose(hp,win,np.asarray(base)))
            if receipt["reason"]!="admitted" or MODEL is None:
                assert row["action"]==base
            verified.append(receipt)
        assert len(by_step)==sum(r["ov"]["kind"]=="card" for r in world["rows"])
        requests=[p.full(seed,outer_inspect=world["tape"][:r["step"]]) for r in inspect]
        cert=self.inspector.check(requests)
        for row,receipt in zip(cert,inspect,strict=True):
            expected=receipt["request"]["rank_card"]["boss"]
            source=row["outer_inspect"]
            assert source["source"]["boss"]==source["pool"]["boss"]==expected
            receipt["boss_verified"]=expected
        try:
            self.bridge.requests=verified
            return Act2Lab.verify_outside(self,seed,world,"card",act2=False)
        finally:
            self.bridge.requests=original


def cleanup():
    global LAB
    if LAB is not None:
        active,LAB=LAB,None
        try:
            active.close()
        except OSError as err:
            print("close",repr(err),flush=True)


def lab():
    global LAB,GENERATION
    if LAB is None:
        GENERATION+=1
        dest=output()/"runtime"/str(os.getpid())/str(GENERATION)
        dest.mkdir(parents=True)
        LAB=Natural(dest,ARTIFACT)
    return LAB


def initialize(artifact,checkpoint):
    global ARTIFACT,MODEL
    ARTIFACT=artifact
    torch.set_num_threads(1)
    Finalize(None,cleanup,exitpriority=100)
    if checkpoint:
        MODEL=Ability().eval()
        item=torch.load(open_pin(checkpoint),map_location="cpu",weights_only=False)
        assert item["schema"]==SCHEMA
        MODEL.load_state_dict(item["weights"],strict=True)


def outcomes(seed):
    records,metrics,errors={},{},{}
    retries={}
    order=("Old","Hybrid") if seed%2==0 else ("Hybrid","Old")
    for arm in order:
        current=None
        for attempt in range(2):
            try:
                active=lab()
                with active.mode(arm=="Hybrid"):
                    current=active.cross_act(seed,LEGACY["Legacy-A2"],chance=True,match_legacy=False)
                records[arm]=current
                if current["verified"]:
                    break
                errors[arm]=current.get("error",current["status"])
                retries.setdefault(arm,[]).append(current)
                cleanup()
            except (RuntimeError,OSError,ValueError,KeyError,AssertionError):
                errors[arm]=traceback.format_exc()
                retries.setdefault(arm,[]).append(dict(error=errors[arm]))
                cleanup()
        if not current or not current["verified"]:
            continue
        errors.pop(arm,None)
        values=summarize(current)
        extras=Counter()
        for d in current["model_requests"]:
            if d.get("reason")=="admitted":
                extras["boss_verified"]+=bool(d.get("boss_verified"))
                if d["choice"]!=d["base"]:
                    j,i=d["choice"],d["base"]
                    hp=d["hp"]
                    extras["predicted_N_overrides"]+=hp[0][j]-hp[0][i]
                    extras["predicted_E_overrides"]+=hp[1][j]-hp[1][i]
                    extras["predicted_Boss_HP_overrides"]+=hp[2][j]-hp[2][i]
                    extras["predicted_Boss_Win_overrides"]+=d["win"][j]-d["win"][i]
        metrics[arm]=dict(values | extras)
    if not errors and MODEL is None:
        old,new=(records[a]["world"] for a in ("Old","Hybrid"))
        for key in ("tape","status","settled","ov_end","act2_milestones","ov_fights","rows","search_log"):
            assert without_times(old[key])==without_times(new[key]), (seed,key)
    path=output()/"worlds"/f"{seed}.json.gz"
    write_gzip(path,dict(seed=seed,arms=records,errors=errors,retries=retries,metrics=metrics))
    receipt=dict(seed=seed,metrics=metrics,errors={k:v.splitlines()[-1] for k,v in errors.items()},world=pin(path))
    save(output()/"progress"/f"{seed}.json",receipt)
    return receipt


def finish(config,records,wall_s):
    eligible=[r for r in records if not r["errors"] and len(r["metrics"])==2
              and all(x["resolved"] for x in r["metrics"].values())]
    metrics,bosses={},{}
    if eligible:
        keys=sorted({k for pair in eligible for arm in pair["metrics"].values() for k in arm})
        values=[{k:np.array([r["metrics"][a].get(k,0) for r in eligible]) for k in keys} for a in ("Old","Hybrid")]
        seed_set=np.asarray([r["seed"] for r in eligible])
        old,hybrid=values
        metrics={k:dict(old=float(old[k].mean()),hybrid=float(hybrid[k].mean()),
                        difference=sample_interval(hybrid[k]-old[k],seed_set,232315)) for k in keys}
        bosses=boss_conversion(old,hybrid)
    count=len(config["seeds"])
    passed=(len(eligible)==count and metrics.get("boss_verified",{}).get("hybrid",0)>0)
    return dict(config,planned=count,completed=len(eligible),passed=passed,metrics=metrics,boss_conversion=bosses,
                records=records,wall_s=wall_s)


def recover(stage):
    source=ROOT/stage
    plan=read(source/"plan.json")
    jobs=[read(p) for p in (source/"jobs").glob("*.json")]
    assert jobs and all(j["active_after"]==0 for j in jobs)
    rows=sorted((read(p) for p in (source/"progress").glob("*.json")),key=lambda r:r["seed"])
    assert len({r["seed"] for r in rows})==len(rows) and all(r["seed"] in plan["seeds"] for r in rows)
    recovered=finish(plan,rows,sum(j["stop"]-j["start"] for j in jobs))
    save(output()/"result.json",dict(recovered,recovered_from=pin(source/"plan.json")))


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=(*MODES,"recover"))
    cli.add_argument("wire")
    cli.add_argument("--weights")
    cli.add_argument("--evaluation")
    cli.add_argument("--smoke")
    cli.add_argument("--workers",type=int,default=12)
    args=cli.parse_args()
    if args.mode=="recover":
        recover(args.wire)
        return
    start=perf_counter()
    wire=ROOT/args.wire/"artifact.json"
    artifact=read(wire)
    seal_ref=eval_ref=smoke_ref=selected=None
    if args.mode!="identity":
        weight_path=ROOT/args.weights/"result.json"
        seal=read(weight_path)
        assert seal["frozen"] and seal["admission"]=="eligible"
        seal_ref=pin(weight_path)
        selected=seal["chosen"]
    if args.mode=="natural":
        path=ROOT/args.evaluation/"result.json"
        evaluation=read(path)
        assert evaluation["role"]=="confirm" and evaluation["sealed"]==seal_ref
        assert evaluation["admission"]=="eligible"
        eval_ref=pin(path)
        smoke_path=ROOT/args.smoke/"result.json"
        smoke=read(smoke_path)
        assert smoke["passed"] and smoke["mode"]=="smoke" and smoke["chosen"]==selected
        smoke_ref=pin(smoke_path)
    seeds=MODES[args.mode]
    config=dict(mode=args.mode,wire=pin(wire),weights=seal_ref,evaluation=eval_ref,smoke=smoke_ref,chosen=selected,
                seeds=list(seeds),workers=args.workers,verification="FULL")
    save(output()/"plan.json",config)
    (output()/"worlds").mkdir()
    (output()/"runtime").mkdir()
    (output()/"progress").mkdir()
    finished,eligible=[],[]
    with ProcessPoolExecutor(max_workers=args.workers,initializer=initialize,
                             initargs=(artifact,selected["checkpoint"] if selected else None)) as pool:
        for r in pool.map(outcomes,seeds):
            finished.append(r)
            if not r["errors"] and len(r["metrics"])==2 and all(x["resolved"] for x in r["metrics"].values()):
                eligible.append(r)
            if len(finished)<5 or len(finished)%16==0:
                print(args.mode,len(finished),len(seeds),"FULL paired",len(eligible),flush=True)
    save(output()/"result.json",finish(config,finished,perf_counter()-start))


if __name__=="__main__":
    main()
