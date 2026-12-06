"""Measure the qualified narrow prototype, or zero-intervention shadow."""
from concurrent.futures import ProcessPoolExecutor
from multiprocessing.util import Finalize
from statistics import median
from time import perf_counter_ns

import torch

from draw_paths import BASE, OUT, RAW, cutoff, open_pin, read, save
from draw_model import ProbabilityEncoder, inputs
from draw_eval import restore
from draw_fit import state
from general_cache import get_tensors
from general_gate import conditions
from general_model import ResourceEncoder
import general_runtime
from general_runtime import Runtime,p
import general_battle
import shared_battle


class DrawJudge:
    def __init__(self,head,threshold,admit=False):
        self.head,self.threshold,self.admit=head.eval(),threshold,admit
        self.encoder=None

    @torch.inference_mode()
    def __call__(self,ctx,deck,best,values,backbone):
        begin=perf_counter_ns()
        if self.encoder is None:self.encoder=ProbabilityEncoder(backbone)
        encoded=self.encoder.material(ctx,deck,[ctx["actor"]])
        ready=perf_counter_ns()
        r=ctx["board"]["hp"]-8*float(self.head(*inputs(encoded))[0])
        end=perf_counter_ns()
        gap=values[best]-r
        move=self.admit and gap>self.threshold
        return best+len(values)*move,dict(f=r,d=values[best],gap=gap,released=move,options=len(values),
              cost_ns=end-begin,head_ns=end-ready,native=ctx["actor"])


def start(meta):
    general_runtime.RAW=RAW
    torch.set_num_threads(1)
    shared_battle.LIVE=Runtime()
    Finalize(None,shared_battle.LIVE.close,exitpriority=20)
    shared_battle.RAW=RAW
    shared_battle.HEAD=restore("R1-P",meta["model"]["weight"])
    shared_battle.POLICY=meta
    shared_battle.Judge=DrawJudge


@torch.inference_mode()
def parity(meta,backbone):
    source=read(BASE/"features-main.json")
    cache=state(read(OUT/"coverage.json")["feature"])["cache"]
    items={r["id"]:r for r in source["roots"] if r["split"]=="dev"}
    head=restore("R1-P",meta["model"]["weight"])
    judge=DrawJudge(head,meta["model"]["threshold"])
    errors=[]
    for row in cache["records"]["dev"]:
        if row["root"]["category"]!="B" or row["root"]["full_candidates"]<2:continue
        packet=read(open_pin(items[row["root"]["id"]]["recipe"]))
        route=next(x for x in packet["routes"] if x["id"]=="F")
        values=list(row["det"].values())
        chosen,raw=judge(route["context"],packet["deck"],0,values,backbone)
        v=get_tensors(cache,torch.tensor([row["actions"]["F"]]))
        expected=route["context"]["board"]["hp"]-8*float(head(*v)[0])
        errors.append(abs(raw["f"]-expected))
        assert chosen==0 and not raw["released"]
        if len(errors)==64:break
    assert len(errors)==64 and max(errors)<=.0001
    return dict(roots=len(errors),max_HP=max(errors))


@torch.inference_mode()
def profiles(backbone,net,matched):
    nets={"R1-E":restore("R1-E",matched),"R1-P":net}
    encoders={"R1-E":ResourceEncoder(backbone),"R1-P":ProbabilityEncoder(backbone)}
    times=[]
    for i,s in enumerate(conditions()[:32]):
        context=next(a["context"] for a in s["routes"] if "context" in a)
        for scope,a in (("actor",[context["actor"]]),("legal",[a["native"] for a in context["actions"]])):
            for k in (("R1-E","R1-P") if i%2==0 else ("R1-P","R1-E")):
                net=nets[k]
                enc=encoders[k]
                net(*inputs(enc.material(context,s["deck"],a)))
                samples=[]
                for _ in range(16):
                    t=perf_counter_ns()
                    x=enc.material(context,s["deck"],a)
                    u=perf_counter_ns()
                    net(*inputs(x))
                    v=perf_counter_ns()
                    samples.append((u-t,v-u))
                times.append(dict(root=s["root"]["id"],scope=scope,arm=k,menu=len(a),
                                  encode_ns=median(x for x,_ in samples),forward_ns=median(y for _,y in samples)))
    result={}
    for arm in nets:
        result[arm]={}
        for scope in ("actor","legal"):
            rows=[r for r in times if r["arm"]==arm and r["scope"]==scope]
            result[arm][scope]=dict(encode_ms=median(r["encode_ns"] for r in rows)/1e6,
                     forward_ms=median(r["forward_ns"] for r in rows)/1e6,
                     menu_limits=[min(r["menu"] for r in rows),max(r["menu"] for r in rows)])
    return dict(summary=result,rows=times)


def run():
    general_runtime.RAW=RAW
    general_battle.OUT,general_battle.cutoff=OUT,cutoff
    torch.set_num_threads(1)
    e=read(OUT/"evaluation.json")
    meta=dict(name="R1-P-prototype" if e["admitted"] else "R1-P-shadow",admit=e["admitted"],model=e["deployment"])
    fit=read(OUT/"fit.json")
    old=fit["controls"].get(str(e["deployment"]["step"]),fit["controls"]["0"])["R1"]
    with Runtime() as rt:
        backbone=p.value().model
        backbone.load_state_dict(rt.model)
    parity_result=parity(meta,backbone)
    timing=profiles(backbone,restore("R1-P",meta["model"]["weight"]),old)
    save(OUT/"cost.json",dict(parity=parity_result,timing=timing))
    result={}
    with ProcessPoolExecutor(10,initializer=start,initargs=(meta,)) as pool:
        for panel in ("Hard","Natural"):
            jobs,ref=shared_battle.original(panel)
            result[panel]=general_battle.evaluate(meta,panel,jobs,ref,10,pool)
            save(OUT/"shadow.json",dict(model=meta,panels=result))
            print(panel,result[panel]["verified"],result[panel]["partitions"].get(panel),flush=True)


if __name__=="__main__":run()
