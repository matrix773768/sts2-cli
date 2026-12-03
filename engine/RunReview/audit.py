"""Reconcile denominators, build snapshots, native identities and exactly-once action coverage before publication."""
import ast
from collections import Counter
from datetime import datetime
import re
from observer import BUILD
from collect import *

def read_lines(path):
    return [json.loads(row) for row in path.read_bytes().splitlines()]

def tape_hash(tape):
    h=0
    for choice in tape:h=(((h<<7)|(h>>57))&0xffffffffffffffff)^choice
    return f"{h:016x}"

def audit():
    contract=read(OUT/"contract.json")
    assert contract["capsule"]==assets.sha(NIGHT/"first-clear.json.gz")
    pins={k:assets.entry(assets.verify(v)) for k,v in (MODELS|DEV).items()}
    assert all(assets.verify(CAP[k]).is_file() for k in ("native","outside","model","meta","checkpoint"))
    frozen=read(NIGHT/"independent-evaluation.json")
    assert frozen["formal_victories"]==[] and frozen["formal_model_runs"]==53248
    source=assets.resolve("experiment-logs/rep10a-v1")
    bounds=read(NIGHT/"contract.json")
    reserved=[bounds[k] for k in ("training_worlds","development_full","development_donors")]
    reserved+=list(frozen["worlds"].values())+[read(NIGHT/"recovery.json")["confirmation_donors"]]
    assert all(not set(WORLDS).intersection(range(lo,hi+1)) for lo,hi in reserved)
    assert SEED not in RNG and SEED not in WORLDS and len(set(RNG))==32
    r=zipped(LOG/"donor-observed.json.gz");t=zipped(LOG/"donor-replay.json.gz")
    assert r["tape"]==t["tape"]==CAP["independent"]["tape"] and r["actions_hash"]==CAP["original"]["actions_hash"]
    assert tape_hash(r["tape"])==r["actions_hash"]
    assert tape_hash([*r["tape"][:-1],r["tape"][-1]^1])!=r["actions_hash"]
    assert r["pass"]==[1,2,3,4] and r["status"]=="Victory" and r["interventions"]==[]
    assert r["final_hp"]==22 and len(r["detail"])==len(r["tape"])==623
    for x in r["detail"]:
        assert x["menu"][x["native"]]==x["action"]
        assert len(x["potions"])==len(x["slots"])
        if "board" in x:assert x["board"]["potions"]==x["potions"]
    by_step=[s["step"] for s in read(OUT/"outside-actions.json")]
    turns=0
    for p in (OUT/"fights").glob("*.json"):
        b=read(p); turns+=len(b["turns"])
        for turn in b["turns"]:
            for step in turn["steps"]:
                i=step["step"]-1
                assert step["physical"]==r["tape"][i] and step["board"]["hand"]==r["detail"][i]["board"]["hand"]
                by_step.append(i+1)
    assert sorted(by_step)==list(range(1,624)) and turns==112
    roots=read(OUT/"root-validation.json")
    assert len(roots)==23 and sum(g["original_combat_steps"] for g in roots)+len(read(OUT/"outside-actions.json"))==623
    assert all(g["models_matching_full_board_menu_and_enemy_ids"]==list(MODELS) for g in roots)
    builds=read(OUT/"builds.json");rich=read(OUT/"build-card-details.json")
    assert builds.keys()==rich.keys()
    for k,b in builds.items():
        assert [[c["kind"],c["level"]] for c in rich[k]["cards"]]==b["deck"]
        if k.startswith("boss"):
            for a,bb in (("live_slots","slots"),("live_potions","potions"),("live_relics","relics"),("hp","hp"),("gold","gold")):
                assert rich[k][a]==b[bb]
    direct=read_lines(OUT/"fixed-entry-trials.jsonl");assert len(direct)==3036
    assert len({(s["model"],s["floor"],s["mode"],s["rng"]) for s in direct})==len(direct)
    death=read(OUT/"fixed-entry-deaths.json")
    key=lambda x:(x["model"],x["floor"],x["rng"],x["actions_hash"] if "actions_hash" in x else x["action_hash"])
    assert {key(x) for x in death}=={key(x) for x in direct if x["status"]=="Death"}
    assert all(s["fatal"]["write"][0]=="rep9d_hp" and s["fatal"]["write"][2]==0 for s in death)
    main=read_lines(OUT/"same-world-paired.jsonl")
    assert len(main)==132 and all([r["rng"] for r in main if r["model"]==tag]==[SEED,*RNG] for tag in MODELS)
    dev=read(OUT/"development-act1.json")
    for tag in DEV:
        g=read_lines(OUT/"development-worlds"/(tag+".jsonl"))
        assert [r["seed"] for r in g]==WORLDS and Counter(r["act1_cause"] for r in g)==dev[tag]["causes"]
    for tag,report in read(OUT/"archived-act1.json").items():
        g=report["combined"]
        assert g["before"]+g["reached_failed"]+g["passed"]==g["n"]==frozen["models"][tag]["combined"]["n"]
    branches=read(OUT/"single-action-full.json")
    assert all(any(s["original"] and s["hash"]==CAP["original"]["actions_hash"] for s in g["outcomes"]) for g in branches)
    sweep=read(OUT/"action-sweep.json")
    assert len(sweep)==7 and all(any(o["greedy"] for o in x["selected"]) for x in sweep)
    groups={}
    for sub in ("same-world","fixed","development","same-observed","dev-observed","single-action-full","development-processed","development-boss-builds"):
        groups[sub]=[assets.entry(p) for p in sorted((LOG/sub).glob("**/*.gz"))]
    groups["receipts"]=[assets.entry(LOG/n) for n in ("donor-replay.json.gz","donor-observed.json.gz","same-world-processed.json.gz","terminal-inventory.json")]
    groups["previous-formal"]=[assets.entry(p) for p in sorted((source/"final").glob("*.json.gz"))]+[
        assets.entry(p) for p in sorted((source/"full-replication").glob("*.json.gz"))]
    assert [len(groups[k]) for k in ("same-world","fixed","development","same-observed","dev-observed","previous-formal")]==[4,92,64,132,512,52]
    profiles=read(OUT/"boss1-build-profiles.json")
    for tag in DEV:
        cases=zipped(LOG/"development-boss-builds"/(tag+".json.gz"))
        assert len(cases)==sum(dev[tag]["boss"][k]["n"] for k in ("all/won","all/failed"))
        for k in ("all/won","all/failed"):assert profiles[tag][k]["n"]==dev[tag]["boss"][k]["n"]
    save(LOG/"raw-index.json.gz",groups)
    archive=dict(base=contract["base"],local_timezone="Asia/Shanghai",run_started="2026-12-03T11:08:40+08:00",
        audited=datetime.now().astimezone().isoformat(timespec="seconds"),training_updates=0,
        primary_native=CAP["native"],public_observer=assets.entry(OBS),terminal_reader=assets.entry(BUILD/"target/release/rep10a1_terminal.exe"),
        outside=CAP["outside"],frozen_models=pins,
        raw_index=assets.entry(LOG/"raw-index.json.gz"),groups={k:len(v) for k,v in groups.items()},
        counts=dict(historical_worlds_per_candidate=13312,historical_model_runs=53248,same_world_full=132,
             fixed_donor_battles=len(direct),failure_site_battles=sum(len(g) for x in read(OUT/"counterfactuals.json") for g in x.get("failure_root_trials",{}).values()),
             development_greedy_full=512,original_actions=623,original_combats=23,original_rounds=turns,
             validated_death_replays=len(death),single_action_full_research=sum(len(g["outcomes"]) for g in branches),
             local_sweep_terminal=sum(len(g["trials"]) for g in sweep),unopened_pack_forks=len(read(OUT/"unopened-card-packs.json"))))
    pretty(OUT/"archive.json",archive)
    docs=[REPO/"docs"/n for n in ("m1-rep-10a1-results.md","m1-rep-10a1-first-clear-review.md")]
    assert list(map(int,re.findall(r"^- `(\d+)` ",docs[1].read_text(encoding="utf8"),re.M)))==list(range(1,624))
    for f in docs:
        for rel in re.findall(r"\]\(([^)]+)\)",f.read_text(encoding="utf8")):assert (f.parent/rel).is_file(),rel
    for p in HERE.glob("*.py"):ast.parse(p.read_text(encoding="utf8"))
    for p in OUT.rglob("*.json"):read(p)
    print(json.dumps(archive["counts"]))

if __name__=="__main__":audit()
