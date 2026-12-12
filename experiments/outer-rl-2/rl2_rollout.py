"""Natural FULL rollout. Frozen RL-0 policy parameterization and menu mask."""
import rl2_env
from hashlib import sha256
from math import log
from time import perf_counter,process_time
import numpy as np
import torch
import continuations as native
from choice import decide as matched
from rl_policy import features, public_request, ActorCritic
from rl_natural import request_for,check_search
from tp8_natural_run import all_cpu
from rl_metrics import compact
from rl2_reward import settle
from rl2_env import JOB, open_pin,save,pin

stock_init=native.initialize
stock_checked=native.checked_play


def checked(seed,intervention=None):
    """Quarantine only reproducible failures of the frozen plan assertions."""
    traces=[]
    for _ in range(2):
        try:
            result=stock_checked(seed,intervention)
        except RuntimeError:
            bridge=native.lab().bridge
            bridge.err.flush()
            stderr=(bridge.work/"stderr").read_text(errors="replace")
            if "collect.rs:1006:50:" in stderr and "planned C missing" in stderr:
                reason="planned C missing"
            elif "collect.rs:1000:21:" in stderr and "assertion failed: ended" in stderr:
                reason="terminal plan did not end"
            else:
                raise
            traces.append(dict(stderr=stderr,requests=bridge.requests,reason=reason))
            native.close()
            continue
        assert not traces,"nonreproducible native plan failure"
        return result
    assert traces[0]["requests"]==traces[1]["requests"] and traces[0]["reason"]==reason
    spec=native.SPEC
    path=JOB/"quarantine"/spec["name"]/f"{seed}.json.gz"
    save(path,dict(seed=seed,spec=spec,reason=reason,traces=traces))
    status="NativeCMismatch" if reason=="planned C missing" else "NativeTerminalMismatch"
    return dict(seed=seed,status=status,resolved=False,full=False,proof_s=0.,
                intervention=intervention,metrics={"clear2":0},decisions=[],quarantine=pin(path)),None


def prior(n,base,alpha):
    prob=torch.full((n,), (1-alpha)/n)
    prob[base]+=alpha
    return prob


def initialize(spec):
    global model
    stock_init(spec)
    if spec["mode"] in ("sample","greedy"):
        model=ActorCritic().eval()
        data=torch.load(open_pin(native.POLICY["checkpoint"]),map_location="cpu",weights_only=False)
        model.load_state_dict(data["model"])
    native.decide=decide
    native.play=play
    native.checked_play=checked


@torch.no_grad()
def decide(raw,policy,intervention):
    assert intervention is None
    mode=native.SPEC["mode"]
    if mode=="eval":
        return matched(raw,policy,None)
    identity=policy["checkpoint"]["sha256"]
    seed=current_seed
    req = public_request(raw)
    dec = req["decision"]
    opts = dec["candidates"]
    ids = [o["id"] for o in opts]
    legal = [i for i in range(len(req["legal"])) if i != req["mask"]]
    assert len(set(ids)) == len(ids) and dec["base"] in ids
    assert all(i in legal and req["legal"][i]==o["action"] for i,o in zip(ids,opts))
    behavior=mode
    cause = ("forced" if len(legal)==1 else "partial_menu" if ids!=legal else
             "missing_projection" if any(o["projection"] is None and dec["kind"]!="route"
                  and o["action"]!="ConfirmDeckSelection" for o in opts) else behavior)
    receipt = dict(step=req["step"],kind=dec["kind"],base=dec["base"],choice=dec["base"],
                   reason=cause,policy=identity,act=req["public"]["act"],seconds=0.)
    if cause not in ("sample","greedy"):
        return dec["base"],receipt
    s,o,base = features(req)
    lp,v = model(s[None],o[None],prior(len(ids),base,policy["alpha"])[None])
    prob = lp[0].double().softmax(-1).numpy()
    assert np.isfinite(prob).all() and torch.isfinite(v).all() and np.all(prob>0)
    uniform = (int.from_bytes(sha256(f"outer-rl-2/sample/{seed}/{req['step']}".encode()).digest()[:8],"big") >> 11) / 2**53
    i = min(len(ids)-1, int(np.searchsorted(prob.cumsum(),uniform,side="right"))) if cause=="sample" else int(prob.argmax())
    receipt.update(choice=ids[i],index=i,behavior_p=float(prob[i]) if cause=="sample" else 1.,
                   logp=log(float(prob[i])) if cause=="sample" else 0., old_v=float(v[0]),
                   probs=prob.tolist(),uniform=uniform if cause=="sample" else None)
    return ids[i],receipt



def play(seed,intervention=None):
    global current_seed
    current_seed=seed
    engine=native.lab()
    engine.intervention=None
    spec=native.SPEC
    scope="off" if spec["mode"]=="legacy" else "all"
    procs=("bridge","act_proof","proof","outer_proof","boundary_proof")
    before=all_cpu(engine)
    cpu,wall=process_time(),perf_counter()
    record=engine.cross_act(seed,("ORL2",scope,"research"),chance=True,match_legacy=False)
    run=perf_counter()-wall
    record["result"].pop("world",None)
    if not record["verified"]:
        save(JOB/"failures"/spec["name"]/f"{seed}-trace.json.gz",record)
        raise RuntimeError(record.get("error",record["status"]))
    w=record["world"]
    resolved=record["status"] in ("Death","Boss2Clear")
    ds=[r for r in record["model_requests"] if r["reason"] in ("sample","greedy")]
    if resolved:
        record["search_proof"]=check_search(record,"o96")
        record["reward"]=settle(w,ds,engine,seed)
    s=compact(seed,record)
    s.update(full=True,proof_s=sum(v for k,v in record["proof"].items() if k.endswith("_s")),
        metrics_search=record.get("search_proof"),intervention=None,tape=w["tape"],
        verified=native.pack_proofs(record),decisions=record["model_requests"],
        reward=record.get("reward"),ending=[w["ov_end"][k] for k in ("act","floor","hp")],
        fights=len(w["settled"]),boss=[(f["boss"],f["entry"],v["entry"]) for f,v in
            zip(w["settled"],w["ov_fights"]) if f["boss"] and f["entry_step"]==v["step"]],
        menus=[public_request(request_for(w,r)) for r in w["rows"] if r["ov"]["kind"]!="fixed"])
    if not resolved or spec["name"].startswith("pilot-mini"):
        s["witness"]=record
    after=all_cpu(engine)
    s["cost"]={k:(after[q.pid]-before.get(q.pid,0))/1e9 for k in procs
               if (q:=getattr(engine,k).proc) is not None}
    s["cost"].update(host=process_time()-cpu,run=run,post=perf_counter()-wall-run)
    return s,w
