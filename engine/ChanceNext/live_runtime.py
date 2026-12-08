"""Run profiled legacy and cached CHANCE with complete independent physical replay."""
from collections import Counter, defaultdict
import ctypes as ct
from ctypes import wintypes as wt
from math import isfinite
from statistics import fmean
from time import perf_counter_ns, process_time_ns

from paths1 import OUT, PREVIOUS, REPO, open_pin, read, runtime_paths
from chance_design import is_b, retain, sample
from chance_runtime import Runtime, TERMINAL
from pipeline import Lane, Native, digest, p
from runtime_audit import parity
from guard import win


def cond_key(root, i):
    # The exact CHANCE-0 online key namespace makes matched legacy/fast and archived
    # replay possible. New independent source seeds make their physical root IDs new.
    return sample(root, "actual-intervention", i)


def normalize(world, lane, deck, actor):
    """Validate the native short response before it can influence the live world."""
    status=world["status"]
    row=dict(key=world["key"], status=status, physical=world["steps"], search=0,
             native_profile=world["profile1"], verified=False)
    if status=="FirstC":
        row["actions"]=world["chance_actions"]
        row["first_c"]=world["chance_endpoint"]
        row["quote"]=lane.score(dict(c_menu=[dict(end=row["first_c"]["board"])],deck=deck))[1][0]
    elif status in TERMINAL and len(world["settled"])==1:
        fight,=world["settled"]
        row["actions"]=fight["actions"]
        if fight["cs"]:
            return dict(row, failure="terminal crossed C")
        row["terminal"]={k:fight[k] for k in ("hp","win","entry","potions","after")}
        row["cs"]=None
        row["hp"]=row["quote"]=fight["hp"]
    else:
        return dict(row, failure=status, actions=world["chance_actions"])
    path=[a[1] for a in row["actions"]]
    if path[:1]!=[actor] or len(path)!=row["physical"] or (
            "first_c" in row and row["first_c"]["step"]!=len(path)-1):
        row["failure"]="short native binding or stop mismatch"
    if not isfinite(row["quote"]):
        row["failure"]="nonfinite C quote"
    if world.get("chance_events") is not None:
        row["events"]=world["chance_events"]
        row["views"]=[{k:s[k] for k in ("board","menu","native")} for s in world["rows"]]
    return row


def proof_job(root, row):
    if row.get("failure"):
        return None
    return dict(root["job"],search=False,open=True,audit_root=False,
                paired_sample=row["key"],paired_audit=[a[1] for a in row["actions"]],chance_first_c=True)


class MeasuredRuntime(Runtime):
    def __init__(self, exe):
        super().__init__()
        runtime_paths()
        self.research=exe
        self.reference=exe
        self.profiles=defaultdict(Counter)
        self.scope="rollout"

    def run(self, job, **args):
        world,menus,clocks=super().run(dict(job,profile1=True),**args)
        scope=self.profiles[self.scope]
        scope.update({f"rust_{k}":v for k,v in world.get("profile1",{}).items()})
        scope.update({k:(v*1e9 if k=="play_s" else v) for k,v in clocks.items()})
        scope["prefix_us"]+=world.get("restore_us",0)
        scope["generated_ns"]+=sum(m["generation_ns"] for m in world["search_log"])
        scope["calls"]+=1
        worker=self.local.processes[args.get("engine","research")]
        path=worker.work/"profile1.json"
        if path.exists():
            scope.update({f"episode_{k}":v for k,v in read(path).items()})
        return world,menus,clocks

    def fixed_menu(self,root):
        q=dict(root["job"],one_step=True,audit_root=False,audit_root_public=True)
        self.scope="legacy_reference_menu"
        frozen,_,_=self.run(q,engine="reference")
        self.scope="legacy_snapshot_menu"
        actual,_,_=self.run(dict(q,audit_capture=True))
        menu,=actual["search_log"]
        parity(menu,frozen["search_log"][0])
        assert actual["hash"]==frozen["hash"]
        assert len(menu["options"])==menu["count"]
        self.scope="legacy_short"
        return actual["audit_root_public"],menu


class LiveLane:
    def __init__(self):
        runtime_paths()
        build=read(OUT/"build.json")
        exe=open_pin(build["binary"])
        self.conditional=MeasuredRuntime(exe)
        self.bridge=Native(exe,True)
        self.lanes={"JB":Lane("O96","compact"),"B40":Lane("O96","compact")}
        self.lanes["JB"].sc.model.load_state_dict(self.conditional.model)
        route=read(REPO/"experiments/m1-rep-17-capacity-1e/first/act1-route-policy.json")
        state=p.torch.load(open_pin(route["hard"]),map_location="cpu",weights_only=True)
        assert state["identity"]["arm"]=="B40" and state["identity"]["updates"]==98304
        self.lanes["B40"].sc.model.load_state_dict(state["weights"],strict=True)

    def close(self):
        self.bridge.close()
        self.conditional.close()

    def cpu_snapshot(self):
        def proc_ns(process):
            if process is None:
                return 0
            stamps=[wt.FILETIME() for _ in range(4)]
            win.checked(win.times(wt.HANDLE(int(process._handle)),*(ct.byref(x) for x in stamps)))
            return sum((x.dwHighDateTime<<32)|x.dwLowDateTime for x in stamps[2:])*100
        return dict(python_ns=process_time_ns(),native_live_ns=proc_ns(self.bridge.proc),
                    native_legacy_ns=sum(proc_ns(q.proc) for q in
                                         getattr(self.conditional.local,"processes",{}).values()),
                    native_proof_ns=proc_ns(self.conditional.proof.proc))

    def fight(self,entry,arm,*,k=0,model="JB",budget=96,mode="fast",trace=False,cpu_profile=False):
        cpu0=self.cpu_snapshot() if cpu_profile else {}
        t0=perf_counter_ns()
        job=entry["job"]
        req=dict(job,open=True,search=True,transition_limit=budget,audit_root=False,
                 chance_online=k>0,chance_cached=mode in {"fast","inline"},
                 profile1=True,chance_trace=trace)
        assert mode!="legacy" or model=="JB"
        lane=self.lanes[model]
        lane.clock=Counter()
        counted=Counter()
        pending=[]
        receipts=[]
        key_request=[]
        self.conditional.profiles.clear()

        def root_at(tape):
            root_job=dict(job,prefix=job["prefix"]+tape)
            return dict(id=f'{job["seed"]}:{len(root_job["prefix"])}',job=root_job)

        def auxiliary(message):
            if "chance_key_request" in message:
                pos=message["chance_key_request"]
                timer=perf_counter_ns()
                # Practice fight decisions are contiguous, including queued plan actions.
                key_root=dict(id=f'{job["seed"]}:{len(job["prefix"])+pos}')
                keys=[cond_key(key_root,i) for i in range(k)]
                key_request.append((pos,keys))
                counted["key_hash_ns"]+=perf_counter_ns()-timer
                return keys
            return lane.outer(message)

        def judge(message):
            timer=perf_counter_ns()
            selected,values=lane.score(message)
            counted["deterministic_score_ns"]+=perf_counter_ns()-timer
            gate=message.get("chance_root")
            if gate is None:
                return selected,values
            gate_start=perf_counter_ns()
            root=root_at(gate["tape"])
            steps=len(gate["tape"])
            first=gate["actor"]
            expected=[cond_key(root,i) for i in range(k)]
            if mode=="legacy":
                before,menu=self.conditional.fixed_menu(root)
                assert is_b(menu) and menu["actor"]==first and before["board"]==gate["board"]
                assert before["masked"]==gate["masked"] and before["deck"]==message["deck"]
                assert menu["options"]==message["c_menu"] and menu["scores"]==values
                fallback,deterministic,*_=retain(menu)
                assert deterministic["menu_index"]==selected
                samples=[]
                jobs=[]
                for key in expected:
                    result,check=self.conditional.rollout(root,fallback,key,before,"P-A",witness=trace)
                    if check is None:
                        result["verified"]=False
                    if trace:
                        witness=result["witness"]
                        result["events"]=witness["events"]
                        result["views"]=[{k:s[k] for k in ("board","menu","native")} for s in witness["inputs"]]
                    samples.append(result)
                    jobs.append(check)
                public_digest=digest(before)
            else:
                assert key_request.pop()==(steps,expected)
                natives=message["chance_samples"]
                assert [r["key"] for r in natives]==expected
                start=perf_counter_ns()
                samples=[normalize(r,lane,message["deck"],first) for r in natives]
                jobs=[proof_job(root,r) for r in samples]
                counted["embedded_quote_host_ns"]+=perf_counter_ns()-start
                public_digest=None
            valid=all(c is not None for c in jobs)
            if mode in {"inline","legacy"}:
                proof_start=perf_counter_ns()
                self.conditional.verify(list(zip(samples,jobs,strict=True)))
                counted["conditional_proof_inline_ns"]+=perf_counter_ns()-proof_start
                valid=valid and all(x["verified"] for x in samples)
            else:
                pending.extend(zip(samples,jobs,strict=True))
            mean=fmean(x["quote"] for x in samples) if valid else None
            apply=valid and values[selected]-mean>1
            receipts.append(dict(id=root["id"],step=steps,root_public=digest((gate["board"],gate["masked"],message["deck"])),
                                 archived_public=public_digest,actor=first,menu=digest(message["c_menu"]),scores=digest(values),
                                 selected=selected,d_score=values[selected],d_path=message["c_menu"][selected]["actions"],
                                 quote=mean,applied=apply,samples=samples))
            counted["gate_host_ns"]+=perf_counter_ns()-gate_start
            return (selected+len(values) if apply else selected),values

        world,_,_=self.bridge.run(req,judge,auxiliary,lane.clock)
        deployed=(perf_counter_ns()-t0)/1e9
        deploy_cpu=self.cpu_snapshot() if cpu_profile else {}
        native_io=read(self.bridge.work/"profile1.json")
        assert not key_request
        conditional_proof_s=self.conditional.verify(pending) if pending else 0.
        # A failure in the independent review of an apparently supported short path
        # invalidates the corresponding deployment comparison and is explicitly archived.
        sample_valid=all(s.get("verified") or s.get("failure") and q["quote"] is None
                         for q in receipts for s in q["samples"])
        sample_verified=sum(s["verified"] for q in receipts for s in q["samples"])
        if len(world["settled"])!=1 or world["status"] not in TERMINAL:
            return dict(arm=arm,verified=False,status=world["status"],wall_s=deployed,
                        receipts=receipts,steps=world["steps"],sample_verified=sample_verified)
        fight,=world["settled"]
        tape=[a[1] for a in fight["actions"]]
        proof_tick=perf_counter_ns()
        proof,=self.conditional.proof.check([dict(req,search=False,chance_online=False,
                                                 chance_cached=False,paired_audit=tape)])
        actual_proof_s=(perf_counter_ns()-proof_tick)/1e9
        review_cpu=self.cpu_snapshot() if cpu_profile else {}
        verified=proof["status"]=="verified" and all(proof[key]==fight[key]
                   for key in ("hp","win","entry","potions","after","cs"))
        verified=verified and proof["actions"]==[a[2] for a in fight["actions"]] and sample_valid
        logs=world["search_log"]
        gates=[m for m in logs if is_b(m)]
        assert len(receipts)==(len(gates) if k else 0)
        if k:
            for receipt,gate in zip(receipts,gates,strict=True):
                assert receipt["step"]==gate["step"]
                barrier=next(x for x in gate["prefixes"] if x.get("reference") and "event" in x)
                receipt["mechanism"]=barrier["event"]+"/"+barrier["binding"]["kind"]
        overrides=[q for q in logs if "chance_override" in q]
        assert len(overrides)==sum(g["applied"] for g in receipts)
        for m in overrides:
            path=m["options"][m["chance_override"]]["actions"]
            assert tape[m["step"]:m["step"]+len(path)]==path
        streak,longest,delays=0,0,0
        for m in logs:
            chosen=m.get("chance_override",m.get("chosen"))
            admitted=bool(m["has_reference"] and m["count"]>=2) or chosen is not None
            can_win=admitted and any(o["end"].get("terminal") and o["end"]["hp"]>0 for o in m["options"])
            took_win=(chosen is not None and m["options"][chosen]["end"].get("terminal") and
                      m["options"][chosen]["end"]["hp"]>0) or (m["step"]==len(tape)-1 and fight["win"])
            streak=streak+1 if can_win and not took_win else 0
            delays+=bool(streak)
            longest=max(longest,streak)
        return dict(arm=arm,status=world["status"],verified=verified,wall_s=deployed,
                    conditional_proof_offline_s=conditional_proof_s,actual_proof_s=actual_proof_s,
                    actions=fight["actions"],hp=fight["hp"],win=fight["win"],potions=fight["potions"],steps=len(tape),
                    proof_sha=digest(proof),quotes_verified=sample_verified,receipts=receipts,
                    quotes_failed=sum(not s.get("verified") for q in receipts for s in q["samples"]),
                    b_roots=len(gates),queries=len(logs),overrides=len(overrides),
                    actor_fallback=sum("chosen" not in q and "chance_override" not in q for q in logs),
                    generation_ns=sum(m["generation_ns"] for m in logs),
                    search_steps=sum(m["stats"]["steps"] for m in logs),
                    delay_count=delays,longest_delay=longest,
                    native=world["profile1"],native_io=native_io,host=lane.clock,
                    gate_host=counted,legacy={k:dict(v) for k,v in self.conditional.profiles.items()},
                    cpu_deploy={k:v-cpu0[k] for k,v in deploy_cpu.items()},
                    cpu_review={k:v-deploy_cpu[k] for k,v in review_cpu.items()})
