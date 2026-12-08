"""Optional prospective actual B-only intervention, with a separate cost pilot."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from statistics import fmean
from time import perf_counter, time
import threading
import traceback

from chance_analyze import clustered
from chance_design import ONLINE, is_b, rank, retain, room, sample
from chance_panel import world_record
from chance_paths import OUT, RAW, cutoff, open_pin, pin, read, save, sha
from chance_runtime import Runtime, Proof, TERMINAL, p
from pipeline import Lane, Native, digest

CAPS=(96,128,160,224,320)
PILOT_N=24
ROOMS=("Ordinary","Elite","Boss")


class LaneWorld:
    def __init__(self,config):
        self.config=config
        self.conditional=Runtime()
        self.lane=Lane("O96","compact")
        self.lane.sc.model.load_state_dict(self.conditional.model)
        self.bridge=Native(open_pin(read(OUT/"online-build.json")["binary"]),True)
        self.frozen=Native(self.conditional.research,True)

    def close(self):
        self.bridge.close()
        self.frozen.close()
        self.conditional.close()

    def fight(self,entry,arm,budget=96):
        start=perf_counter()
        q=dict(entry["job"],open=True,search=True,transition_limit=budget,audit_root=False,
               chance_online=arm=="CHANCE")
        receipts=[]
        self.lane.clock=Counter()

        def judge(message):
            selected,values=self.lane.score(message)
            gate=message.get("chance_root")
            if gate is None:
                return selected,values
            try:
                job=dict(entry["job"])
                job["prefix"]=job["prefix"]+gate["tape"]
                root=dict(id=f'{job["seed"]}:{len(job["prefix"])}',job=job)
                public,menu,_=self.conditional.fixed_menu(root)
                assert is_b(menu) and menu["actor"]==gate["actor"] and public["board"]==gate["board"]
                assert public["masked"]==gate["masked"] and public["deck"]==message["deck"]
                assert menu["options"]==message["c_menu"] and menu["scores"]==values
                f,d,*_=retain(menu)
                assert d["menu_index"]==selected
                buffer=[]
                for i in range(self.config["k"]):
                    key=sample(root,"actual-intervention",i)
                    result,check=self.conditional.rollout(root,f,key,public,self.config["policy"])
                    if check is None:
                        result["verified"]=False
                    buffer.append((result,check))
                proof_s=self.conditional.verify(buffer)
                samples=[r for r,_ in buffer]
                available=all(r.get("verified") for r in samples)
                price=fmean(r["quote"] for r in samples) if available else None
                apply=available and d["score"]-price > self.config["margin"]
                ref=next(x for x in menu["prefixes"] if x.get("reference") and "event" in x)
                category=ref["event"]+"/"+ref["binding"]["kind"]
                receipts.append(dict(id=root["id"],path=d["path"],quote=price,applied=apply,samples=samples,
                                     mechanism=category,physical=sum(r["physical"] for r in samples),
                                     search=sum(r["search"] for r in samples),proof_s=proof_s))
                return (selected+len(values) if apply else selected),values
            except Exception as exc:
                receipts.append(dict(id=f'{entry["key"]}:{len(gate["tape"])}', path=None, quote=None,
                                     applied=False,samples=[],physical=0,search=0,proof_s=0.0,error=repr(exc)))
                self.conditional.reset()
                return selected,values

        engine=self.bridge if arm=="CHANCE" else self.frozen
        world,_,_=engine.run(q,judge,self.lane.outer,self.lane.clock)
        wall=perf_counter()-start
        if len(world["settled"])!=1 or world["status"] not in TERMINAL:
            return dict(arm=arm,verified=False,status=world["status"],wall_s=wall,receipts=receipts)
        fight,=world["settled"]
        tape=[x[1] for x in fight["actions"]]
        proof,=self.conditional.proof.check([dict(q,search=False,chance_online=False,paired_audit=tape)])
        status=proof["status"]=="verified"
        status=status and proof["actions"]==[x[2] for x in fight["actions"]] and all(
            proof[k]==fight[k] for k in ("hp","win","entry","potions","after","cs"))
        overrides=[m for m in world["search_log"] if "chance_override" in m]
        assert len(overrides)==sum(x["applied"] for x in receipts)
        assert len(receipts)==sum(is_b(q) for q in world["search_log"]) if arm=="CHANCE" else not receipts
        for m in overrides:
            path=m["options"][m["chance_override"]]["actions"]
            assert tape[m["step"]:m["step"]+len(path)]==path
        return dict(arm=arm,verified=status,status=world["status"],hp=fight["hp"],win=fight["win"],
                    potions=fight["potions"],entry=fight["entry"],actions=fight["actions"],proof_sha=digest(proof),
                    menus=len(world["search_log"]),actual_actor=sum("chosen" not in m and "chance_override" not in m
                                              for m in world["search_log"]),
                    B=sum(is_b(q) for q in world["search_log"]),applied=len(overrides),receipts=receipts,
                    search=sum(m["stats"]["steps"] for m in world["search_log"]),wall_s=wall,native_clock=self.lane.clock)


def pool_map(fn, tasks, width):
    with ThreadPoolExecutor(width) as pool:
        for idx in range(0,len(tasks),width):
            if time()+85>=cutoff("assignment"):
                break
            futures=[pool.submit(fn,x) for x in tasks[idx:idx+width]]
            for f in as_completed(futures):
                yield f.result()


def sources(seeds, lanes, stage, target):
    loc=threading.local()
    launched=[]
    entries={k:[] for k in ROOMS}
    refs=[]
    failures=[]

    def one(s):
        f=RAW/"online"/stage/"sources"/f"{s}.json.gz"
        if not f.is_file():
            try:
                if not hasattr(loc,"runtime"):
                    loc.runtime=Runtime(short=False)
                    loc.proof=Proof(p.AUDIT,False)
                    launched.append((loc.runtime,loc.proof))
                data=world_record(loc.runtime,loc.proof,s)
            except Exception:
                data=dict(seed=s,error=traceback.format_exc())
                if hasattr(loc,"runtime"):
                    loc.runtime.reset()
            save(f,data)
        return pin(f),read(f)

    try:
        with ThreadPoolExecutor(lanes) as pool:
            for start in range(0,len(seeds),32):
                if time()+360>=cutoff("assignment"):
                    break
                pending=[pool.submit(one, seed) for seed in seeds[start:start+32]]
                for f in as_completed(pending):
                    ref,data=f.result()
                    refs.append(ref)
                    if "error" in data:
                        failures.append(data)
                        continue
                    for fight in data["fights"]:
                        job=fight["job"]
                        entries[room(job)].append(dict(job=job,key=f'{job["seed"]}-{len(job["prefix"])}',
                                                     baseline_actions=fight["actions"]))
                print("online sources",stage,len(refs),{k:len(v) for k,v in entries.items()},flush=True)
                if all(len(v)>=target for v in entries.values()):
                    break
    finally:
        for r,p_ in launched:
            r.close()
            p_.close()
    n=min(target,*(len(v) for v in entries.values()))
    groups=[sorted(entries[k],key=lambda e:rank("actual-fight",stage,e["key"]))[:n] for k in ROOMS]
    legs=[r for items in zip(*groups,strict=True) for r in items]
    return legs,refs,failures


def evaluate(entries, config, arms, lanes, stage):
    clock=perf_counter()
    locals_=threading.local()
    launched=[]

    def one(entry):
        path=RAW/"online"/stage/"pairs"/(entry["key"]+".json.gz")
        if path.is_file():
            return pin(path),read(path)
        try:
            if not hasattr(locals_,"worker"):
                locals_.worker=LaneWorld(config)
                launched.append(locals_.worker)
            values={}
            # Alternate order across fights to limit systematic warm-up bias.
            order=tuple(arms) if rank(entry["key"],"online-order")[0]%2 else tuple(reversed(arms))
            for name,budget in order:
                answer=locals_.worker.fight(entry,name,budget)
                if name=="O96" and answer["verified"]:
                    assert [x[1] for x in answer["actions"]]==entry["baseline_actions"]
                values[name]=answer
            data=dict(entry=entry,values=values)
        except Exception:
            data=dict(entry=entry,error=traceback.format_exc())
            if hasattr(locals_,"worker"):
                locals_.worker.close()
                launched.remove(locals_.worker)
                del locals_.worker
        save(path,data)
        return pin(path),data
    refs,records=[],[]
    try:
        for ref,row in pool_map(one,entries,lanes):
            refs.append(ref)
            records.append(row)
            if len(refs)%12==0:
                print("online",stage,len(refs),len(entries),round(perf_counter()-clock,1),flush=True)
    finally:
        for lane in launched:
            lane.close()
    return records,refs,perf_counter()-clock


def results(records,arms):
    summary={}
    valid=[r for r in records if "error" not in r and all(a["verified"] for a in r["values"].values())]
    for arm in arms:
        vars_={}
        for category in ("all",*ROOMS):
            sample_=[r for r in valid if category=="all" or room(r["entry"]["job"])==category]
            if not sample_:
                continue
            pair=[(r["entry"]["job"]["seed"],r["values"]["O96"],r["values"][arm]) for r in sample_]
            vars_[category]=dict(
                n=len(pair),gain=clustered([(seed,x["hp"]-b["hp"]) for seed,b,x in pair]),
                rescued=sum(x["win"] and not b["win"] for _,b,x in pair),
                added=sum(b["win"] and not x["win"] for _,b,x in pair),
                potions=sum(x["potions"]-b["potions"] for _,b,x in pair),
                hp=fmean(x["hp"] for _,_,x in pair),wall_s=sum(x["wall_s"] for _,_,x in pair),
                search=sum(x["search"] for _,_,x in pair),B=sum(x["B"] for _,_,x in pair),
                applied=sum(x["applied"] for _,_,x in pair),actual_actor=sum(x["actual_actor"] for _,_,x in pair),
                menus=sum(x["menus"] for _,_,x in pair),quoting_physical=sum(q["physical"] for _,_,x in pair for q in x["receipts"]),
                quoting_search=sum(q["search"] for _,_,x in pair for q in x["receipts"]))
        summary[arm]=vars_
    by_mechanism={}
    used=Counter(q["mechanism"] for item in valid for q in item["values"]["CHANCE"]["receipts"] if q["applied"])
    for mechanism,count in used.items():
        present=[r for r in valid if any(q["applied"] and q["mechanism"]==mechanism
                                        for q in r["values"]["CHANCE"]["receipts"])]
        by_mechanism[mechanism]=dict(applied=count,paired=clustered(
            [(r["entry"]["job"]["seed"],r["values"]["CHANCE"]["hp"]-r["values"]["O96"]["hp"]) for r in present]))
    failed_quotes=[q for item in valid for q in item["values"]["CHANCE"]["receipts"] if "error" in q]
    return dict(verified_pairs=len(valid),attempted=len(records),summary=summary,
                by_mechanism=by_mechanism,quote_errors=failed_quotes,
                errors=[r for r in records if "error" in r or any(not o["verified"] for o in r["values"].values())])


def main(lanes):
    gate=read(OUT/"online-gate.json")
    assert gate["passed"]
    config={k:gate["chosen"][k] for k in ("policy","k","margin")}
    pilot,src,bad=sources(list(range(ONLINE[0],ONLINE[0]+PILOT_N)),lanes,"cost-pilot",6)
    arms=[("O96",96),("CHANCE",96)]+[(f"O{x}",x) for x in CAPS if x>96]
    records,refs,wall=evaluate(pilot,config,arms,lanes,"cost-pilot")
    cost=results(records,[name for name,_ in arms])
    save(OUT/"online-cost.json",dict(fights=refs,sources=src,errors=bad,summary=cost,wall_s=wall))
    if cost["verified_pairs"]<12:
        return
    observed=cost["summary"]
    b=observed["CHANCE"]["all"]["wall_s"]
    name,cap=min(((k,v) for k,v in arms if k!="CHANCE"),key=lambda pair:abs(observed[pair[0]]["all"]["wall_s"]-b))
    # Freeze using pilot cost only. Actual independent labels are collected after this file.
    lock=dict(config=config,budget=cap,compare=name,cost_ratio=observed[name]["all"]["wall_s"]/b,
              gate=sha(OUT/"online-gate.json"),pilot=sha(OUT/"online-cost.json"),
              domain=[ONLINE[0]+512,512],target_per_room=256)
    save(OUT/"online-lock.json",lock)
    entries,src,bad=sources(list(range(ONLINE[0]+512,ONLINE[0]+1024)),lanes,"main",256)
    save(OUT/"online-plan.json.gz",dict(entries=entries,sources=src,errors=bad,policy=lock))
    modes=[("O96",96),("CHANCE",96)]
    control=f"Cost-{name}"
    modes.append((control,cap))
    records,refs,wall=evaluate(entries,config,modes,lanes,"main")
    save(OUT/"online.json",dict(targets=len(entries),files=refs,elapsed_s=wall,
                                result=results(records,[key for key,_ in modes])))


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("--lanes",type=int,default=6)
    main(cli.parse_args().lanes)
