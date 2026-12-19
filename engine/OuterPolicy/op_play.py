"""Run paired natural worlds using frozen battle routing and legal public OV menus."""
from argparse import ArgumentParser
import atexit
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from math import isfinite
from time import perf_counter, time
import traceback

from op_paths import DOMAINS, OUT, OV, POLICY, RAW, deadline, open_pin, pin, play_plan, read, save, sha
from native22 import Native, Proof, p
from official20 import ARM, BattleKernel
from ov_features import CONSTRUCTION_KEYS, root_floor

LAB=None
MATERIAL=("deck","hp","max","gold","relics","potions","potion_slots","belt")
SCOPES={"all":frozenset(("route","card","rest","smith")),"route":frozenset(("route",)),
        "card":frozenset(("card",)),"camp":frozenset(("rest","smith")),"off":frozenset()}
PILOT=[("Official","off","W"),("OV1-Route","route","W"),("OV1-All","all","W")]


class TimedOld:
    def __init__(self):
        from ov_infer import ResearchPredictor
        self.source=ResearchPredictor()
        many=self.source.bv.many
        self.bv_s=0.

        def measured(states):
            begin=perf_counter()
            result=many(states)
            self.bv_s+=perf_counter()-begin
            return result

        self.source.bv.many=measured
        self.timing={}

    def score(self,*args):
        began=perf_counter()
        self.bv_s=0.
        result=self.source.score(*args)
        self.timing=dict(BV_s=self.bv_s,OV_and_public_s=perf_counter()-began-self.bv_s)
        return result


class Interactive(Native):
    def __init__(self,exe):
        super().__init__(exe,True)
        self.controller=None
        self.requests=[]

    def run(self, job, score, outer, clock, *, capture=False):
        self.requests=[]

        def query(message):
            if "ov_menu" not in message:
                return outer(message)
            request=message["ov_menu"]
            chosen,receipt=self.controller(request)
            self.requests.append(receipt)
            return chosen

        return super().run(job,score,query,clock,capture=capture)


class Lab(BattleKernel):
    def __init__(self):
        import official20
        import torch
        torch.set_num_threads(1)
        official20.RAW=RAW/"play-runtime"
        official20.RAW.mkdir(parents=True,exist_ok=True)
        super().__init__()
        self.bridge.close()
        native=read(OUT/"native.json")
        self.bridge=Interactive(open_pin(native["collector"]))
        self.outer_proof=Proof(open_pin(native["proof"]),False)
        self.models={}

    def close(self):
        try:
            self.outer_proof.close()
        finally:
            super().close()

    def model(self,name):
        if name.startswith("OV1"):
            if "OV1" not in self.models:
                self.models["OV1"]=TimedOld()
            return self.models["OV1"]
        from op_features import Online, ProgressBV
        if "progress" not in self.models:
            self.models["progress"]=ProgressBV("cpu",cache_limit=4096)
        if name not in self.models:
            self.models[name]=Online(name,self.models["progress"])
        return self.models[name]

    def controller(self, label, scope, readout):
        model=self.model(label) if scope!="off" and label!="Identity" else None
        enabled=SCOPES[scope]

        def choose(request):
            decision=request["decision"]
            kind,base,options=(decision[k] for k in ("kind","base","candidates"))
            ids={o["id"] for o in options}
            assert len(ids)==len(options) and base in ids and kind in SCOPES["all"]
            public={k:request["public"][k] for k in (*CONSTRUCTION_KEYS,"phase","floor","moves","pos")}
            nodes=request["nodes"]
            total,={pos[1] for pos,room,_ in nodes if room=="Boss"}
            f=root_floor({"ov_pre":public})
            tick=perf_counter()
            prices=[]
            state="outside_scope"
            choice=base
            if kind in enabled and model is not None:
                unknown=any(o.get("projection") is None and not (kind=="route" or o["action"]=="ConfirmDeckSelection") for o in options)
                if unknown:
                    state="projection_missing"
                else:
                    try:
                        prices=model.score(public,nodes,options,kind,0,f,total)
                        key="real_boss_win" if readout=="W" else "diagnostic_mix"
                        fields=("real_boss_win","diagnostic_mix","remaining_floors","terminal_boss_progress")
                        if not ({o["id"] for o in prices}==ids and len(prices)==len(ids) and all(isfinite(o[k]) for o in prices for k in fields)):
                            state="nonfinite_or_incomplete"
                            prices=[]
                        else:
                            choice=max(prices,key=lambda o:(o[key],o["id"]==base,-o["id"]))["id"]
                            state="scored"
                    except ValueError as e:
                        state=f"unsupported_public_query: {e}"
            elif label=="Identity":
                state="identity"
            measured=model.timing if prices and model is not None else {}
            return choice,dict(step=request["step"],kind=kind,base=base,choice=choice,reason=state,
                               options=len(options),scores=prices,seconds=perf_counter()-tick,timing=measured)

        return choose

    def actual(self, seed, variant):
        label,scope,readout=variant
        job=p.full(seed,infer=True,extended=True,record=True,ov_record=True,ov_epsilon=0,ov_control=scope!="off")
        self.bridge.controller=self.controller(label,scope,readout)
        world,result=self.run(job,ARM)
        self.verify_world(world,job,result)
        assert result["verified"] and not result["invalid"],result.get("failure")
        tick=perf_counter()
        responses=self.verify_outside(seed,world,scope)
        result.pop("world",None)
        return dict(variant=variant,seed=seed,world=world,result=result,verified=True,
                    outside_proof_s=perf_counter()-tick,model_requests=list(responses.values()))

    def verify_outside(self,seed,world,scope,*,act2=False):
        """Replay public outside actions and permanent resources from a fresh seed."""
        native,=self.outer_proof.check([p.full(seed,ov_transcript=world["tape"])])
        trace=native["ov_transcript"]
        assert trace["steps"]==world["steps"] and trace["end"]==world["ov_end"]
        assert trace["natural"]==world["ov_fights"]
        responses={r["step"]:r for r in self.bridge.requests}
        for raw,replay in zip(world["rows"],trace["outside"],strict=True):
            assert all(raw[k]==replay[k] for k in ("step","menu","mask"))
            assert raw["ov_pre"]==replay["pre"] and raw["ov_post"]==replay["post"]
            decision=raw["ov"]
            action=raw["action"]
            assert action==world["tape"][raw["step"]] and action!=raw["mask"]
            if decision["kind"]=="fixed":
                assert action==decision["base"]
                continue
            if scope=="off" or (act2 and raw["ov_pre"]["act"]>1):
                assert action==decision["base"]
            else:
                assert responses[raw["step"]]["choice"]==action
            options=decision["candidates"]
            assert len(options)==len({a["id"] for a in options})
            assert all(a["id"]!=raw["mask"] and a["action"]==raw["menu"][a["id"]] for a in options)
            chosen,=(a for a in options if a["id"]==action)
            if chosen["projection"]:
                assert chosen["projection"]=={k:replay["post"][k] for k in MATERIAL}
            if decision["kind"]=="route":
                nodes=world["maps"][raw["pre"]["map"]]
                assert all(a["node"] in replay["pre"]["moves"] for a in options)
                assert nodes[chosen["node"]][0]==replay["post"]["pos"]
        assert (world["status"]=="Death")== (trace["status"]=="Death")
        return responses


def setup():
    global LAB
    LAB=Lab()
    atexit.register(LAB.close)


def run_chunk(work):
    global LAB
    role,part,seeds,variants,limit=work
    path=RAW/"play"/role/f"{part:05d}.json.gz"
    index=path.with_suffix(".receipt.json")
    if index.exists():
        cached=read(index)
        assert cached["seeds"]==seeds and cached["variants"]==variants
        open_pin(cached["raw"])
        return cached
    if path.exists():
        # An interrupted dispatcher may have published a proof archive just
        # before its receipt. Preserve that archive and write the retry apart.
        path=path.with_name(f"{part:05d}-retry.json.gz")
        assert not path.exists()
    began=perf_counter()
    rows=[]
    for seed in seeds:
        if time()>=limit:
            break
        arms={}
        offset=seed%len(variants)
        for variant in variants[offset:]+variants[:offset]:
            try:
                arms[variant[0]]=LAB.actual(seed,variant)
            except Exception:
                arms[variant[0]]=dict(verified=False,error=traceback.format_exc())
                LAB.close()
                LAB=Lab()
        rows.append(dict(seed=seed,arms=arms))
    counts=Counter()
    for row in rows:
        for arm,result in row["arms"].items():
            status=result["world"]["status"] if result["verified"] else "engine_error"
            counts[arm+"/"+status]+=1
    save(path,rows)
    receipt=dict(part=part,seeds=seeds,variants=variants,rows=len(rows),counts=counts,raw=pin(path),wall_s=perf_counter()-began)
    save(index,receipt)
    return receipt


def play(role,variants,count,lanes):
    base,capacity=DOMAINS["pilot" if role=="pilot-card" else role]
    assert 0<count<=capacity
    seeds=list(range(base,base+count))
    variants=[list(v) for v in variants]
    lock=play_plan(role)
    contract=dict(role=role,seeds=seeds,variants=variants,policy=sha(POLICY),lanes=lanes,
                  readout_rule="W=V_B, M=V_F+V_Z+2V_B",tie="official then smallest physical ID")
    if role in ("screen","confirm"):
        contract["model_seal"]=sha(OUT/"model-sealed.json")
        contract["scope_lock"]=sha(OUT/"scope-lock.json")
    if role=="confirm":
        contract["screen_lock"]=sha(OUT/"screen-selection.json")
        if lock.name=="plan-confirm-amended.json":
            contract["amendment"]=sha(OUT/"confirm-amendment.json")
            contract["supersedes"]=sha(OUT/"plan-confirm.json")
    if role=="pilot-card":
        contract["reused_pilot"]=sha(OUT/"plan-pilot.json")
        assert seeds==read(OUT/"plan-pilot.json")["seeds"]
    if lock.exists():
        assert read(lock)==contract
    else:
        save(lock,contract)
    cap=deadline("confirm_latest")
    began=perf_counter()
    chunk=4 if role=="engineering" else 8
    work=[(role,i//chunk,seeds[i:i+chunk],variants,cap) for i in range(0,len(seeds),chunk)]
    parts=[]
    counts=Counter()
    failed=False
    with ProcessPoolExecutor(max_workers=lanes,initializer=setup) as pool:
        for i in range(0,len(work),3*lanes):
            wave=Counter()
            for receipt in pool.map(run_chunk,work[i:i+3*lanes],chunksize=1):
                parts.append(receipt)
                wave.update(receipt["counts"])
                if len(parts)%8==0:
                    print(role,len(parts),len(work),round(perf_counter()-began,1),flush=True)
            counts.update(wave)
            failed=sum(v for k,v in wave.items() if k.endswith("/engine_error"))>=3
            if failed or time()>=cap:
                break
    save(OUT/f"play-{role}.json",dict(plan=sha(lock),parts=parts,counts=counts,processed=sum(p["rows"] for p in parts),
                                   assigned=count,lanes=lanes,wall_s=perf_counter()-began,systemic_native_error=failed))
    if failed:
        raise RuntimeError("Three native or proof errors in one wave. Preserved completed and failed shards.")


if __name__=="__main__":
    parser=ArgumentParser(); parser.add_argument("role"); parser.add_argument("--count",type=int,default=512)
    parser.add_argument("--lanes",type=int,default=8); args=parser.parse_args()
    if args.role=="engineering":
        variants=[("Official","off","W"),("Identity","all","W"),("OV1-All","all","W")]
    elif args.role=="pilot":
        variants=PILOT
    elif args.role=="pilot-card":
        variants=[("OV1-Card","card","W")]
    else:
        variants=read(OUT/("screen-lock.json" if args.role=="screen" else "screen-selection.json"))["variants"]
    play(args.role,variants,args.count,args.lanes)
