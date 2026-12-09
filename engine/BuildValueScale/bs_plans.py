"""Public snapshot selection, held-out recipes, and time-bounded production."""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
import gzip
import shutil
from time import perf_counter, time

import orjson

from bs_paths import OUT, RAW, deadline, open_pin, read, save, sha
from bs_reuse import fingerprint, key, pick_fields, snapshots, stage
from enemy_features import registry

ROLE_SLOTS = ("elite", "boss", "elite", "low", "boss", "ordinary", "elite", "boss", "low", "ordinary")
SUPPLEMENT_SLOTS = ("low", "elite", "low", "ordinary", "low", "elite", "boss", "low", "ordinary", "elite")
DEV_DOSE = 2
CONFIRM_DOSE = 4
GROWTH_N = 32


def rare_score(snapshot):
    cards={c["kind"] for c in snapshot["public"]["deck"]}
    relics={r[0] for r in snapshot["public"]["relics"]}
    self_damage="Rupture" in cards and bool(cards & {"Hemokinesis", "Bloodletting", "Offering"})
    exhaust=bool(cards & {"FeelNoPain","DarkEmbraceCard","Corruption"} or "CharonsAshes" in relics) and bool(
        cards & {"BurningPact","SecondWind","TrueGrit","Severance"})
    hits=bool(cards & {"SwordBoomerang","Pummel","Whirlwind"}) and bool(cards & {"Inflame","SpotWeakness","LimitBreak"})
    energy=bool(cards & {"Offering","Bloodletting","SeeingRed","Sentinel"}) and bool(
        cards & {"PommelStrike","BurningPact","DarkEmbraceCard"} or "SneckoEye" in relics)
    return 4*int(self_damage)+2*int(exhaust)+int(hits)+int(energy)


def verify_input(ref):
    path = open_pin(ref)
    payload = path.read_bytes()
    return orjson.loads(gzip.decompress(payload) if path.suffix == ".gz" else payload)


def region_pool(public, tier):
    if tier == "Boss":
        boss = public["boss"]
        assert registry()[boss]["region"].lower() == public["region"].lower()
        return [boss]
    if tier == "ordinary":
        tier = "Weak" if public["monster_visits"]<3 else "Normal"
    return sorted(e for e, meta in registry().items()
                  if meta["tier"] == tier and meta["region"].lower() == public["region"].lower())


def ranked(items, *identity):
    return sorted(items, key=lambda value: key(*identity,value))


def source_objects(role):
    basis = read(OUT / "fresh-sources.json")
    for r in basis["pins"]:
        if r["spec"]["role"] == role:
            restored = verify_input(r["file"])
            assert restored["spec"] == r["spec"] and restored["verified"]
            yield restored


def choose_view(record, views):
    id = record["spec"]["index"]
    target = ("early", "middle", "late")[id%3]
    return min(views, key=lambda r:(stage(r["public"]["floor"]) != target,
                                  r["public"]["floor"] == 0, key("heldout-view",id,r["step"])))


def pair_jobs(role, record, group, views, enc, hp, doses, kind):
    from bs_collect import task
    seed = record["spec"]["seed"]
    for fold in range(2):
        for i in range(doses):
            common_key = key(role, group, enc, hp, fold, i)
            for j, (prefix, public) in enumerate(views):
                h = min(hp, public["max"])
                yield task(seed,prefix,public,enc,h,role,f"{group}/{fold}/{i}/{j}",common_key,
                           kind=kind, unit=group, view=j, fold=fold, condition=i)


def absolute_and_growth(role):
    cases = []
    growth = 0
    for record in source_objects(role):
        source = record["spec"]
        seed = source["seed"]
        choices = snapshots(record)
        if not choices:
            continue
        anchor = choose_view(record, choices)
        s = anchor["public"]
        tape = record["world"]["tape"]
        encs = [*ranked(region_pool(s,"ordinary"), role,seed,"ordinary")[:2],
                *ranked(region_pool(s,"Elite"), role,seed,"elite")[:2], s["boss"]]
        dose = DEV_DOSE if role == "dev" else CONFIRM_DOSE
        for enc in encs:
            group = f"{seed}/absolute/{enc}/full"
            cases.extend(pair_jobs(role, record, group, [(tape[:anchor["step"]],s)], enc,s["max"], dose,"absolute"))
        low = max(1, min(int(.35*s["max"]), s["hp"]))
        for enc in (encs[2], encs[-1]):
            group = f"{seed}/absolute/{enc}/low"
            cases.extend(pair_jobs(role, record, group, [(tape[:anchor["step"]],s)], enc,low, max(1,dose//2),"absolute"))
        if role != "confirm" or growth >= GROWTH_N:
            continue
        by_floor = {q["public"]["floor"]:q for q in choices}
        k = ((3,5)[source["index"]%2])
        eligible = [(f,f+k) for f in by_floor if f>=1 and f+k in by_floor]
        if not eligible:
            continue
        old, new = [by_floor[f] for f in ranked(eligible,role,seed,"growth-pair")[0]]
        pairs = [(tape[:v["step"]],v["public"]) for v in (old,new)]
        enc = ranked(region_pool(old["public"],"Elite"),role,seed,"growth-encounter")[0]
        hp = min(v[1]["max"] for v in pairs)
        cases.extend(pair_jobs(role, record, f"{seed}/growth/{k}",pairs,enc,hp,4,f"growth_{k}"))
        growth += 1
    return cases


def marginal_items(extra_relic=False):
    from bs_collect import StandardLab
    lab = StandardLab()
    samples = []
    try:
        for record in source_objects("marginal"):
            seed, i = (record["spec"][k] for k in ("seed","index"))
            kind = ("card", "smith", "relic")[i%3]
            if extra_relic and kind!="relic":
                continue
            tape = record["world"]["tape"]
            for row in record["world"]["rows"]:
                allowed = [x for x in row["ov"].get("candidates", ()) if kind != "smith" or x["action"].startswith("SmithCard")]
                if kind == "relic":
                    allowed = [dict(id=i,action=x) for i,x in enumerate(row["menu"]) if i!=row["mask"] and
                               x in ("PickRelicReward", "SkipRelic")]
                    if extra_relic and len(allowed)<2:
                        for idx, description in row["offers"]["rewards"]:
                            if description.startswith("Relic/"):
                                native=(f"TakeReward {{ idx: {idx} }}",f"SkipReward {{ idx: {idx} }}")
                                allowed=[dict(id=j,action=a) for j,a in enumerate(row["menu"]) if j!=row["mask"] and a in native]
                                if len(allowed)==2:
                                    break
                elif row["ov"]["kind"] != kind:
                    continue
                if len(allowed) < 2:
                    continue
                ordered = sorted(allowed, key=lambda a:(a["id"]!=row["ov"]["base"], key(kind,seed,a["id"])))
                views = []
                for a in ordered[:2]:
                    prefix = tape[:row["step"]] + [a["id"]]
                    audit = lab.inspect(seed, prefix)
                    if "source" not in audit or not audit["source"]["boss"] or audit["source"]["hp"]<=0:
                        break
                    views.append((prefix,pick_fields(audit["source"])))
                if len(views)!=2 or fingerprint(views[0][1])==fingerprint(views[1][1]):
                    continue
                hp = min(s["max"] for _,s in views)
                enc = ranked(region_pool(views[0][1], "Elite"),kind,seed)[0]
                role = "relic" if extra_relic else "marginal"
                samples.extend(pair_jobs(role,record,f"{seed}/{role}/{kind}",views,enc,hp,4,f"marginal_{kind}"))
                break
    finally:
        lab.close()
    return samples


def panel_items(role):
    stored = OUT / f"battle-plan-{role}.json.gz"
    if stored.exists():
        return read(stored)
    return marginal_items(role=="relic") if role in ("marginal","relic") else absolute_and_growth(role)


def world_pool(limit=None):
    groups = read(OUT / "reuse-ov2.json")["shards"]
    if limit is not None:
        groups = groups[:max(1,(limit+23)//24)]
    gathered = []
    for shard in groups:
        for r in verify_input(shard["file"]):
            if not r["snapshots"]:
                continue
            all_views = [v for v in r["snapshots"] if v["public"]["floor"]>0] or r["snapshots"]
            # Preserve one diverse snapshot per phase before revisiting a source.
            by_stage = defaultdict(list)
            for v in all_views:
                by_stage[stage(v["public"]["floor"])].append(v)
            chosen = [min(pool,key=lambda v:key("sample-snapshot",r["seed"],v["step"])) for pool in by_stage.values()]
            chosen.sort(key=lambda v:key("sample-stage-order",r["seed"],v["step"]))
            rest = sorted((v for v in all_views if v not in chosen),key=lambda v:key("snapshot-revisit",r["seed"],v["step"]))
            rare=sorted((v for v in all_views if rare_score(v)>0),key=lambda v:(-rare_score(v),
                        key("rare-snapshot",r["seed"],v["step"])))
            gathered.append((r["seed"],r["tape"],chosen+rest,rare))
    gathered.sort(key=lambda w:key("source-order",w[0]))
    return gathered


def make_training(pool, offset, count, role):
    from bs_collect import task
    out = []
    for i in range(offset, offset+count):
        lap, j = divmod(i,len(pool))
        seed,tape,views,rare = pool[j]
        supplemental=role=="supplement"
        use_rare=rare and (j%2==lap%2 if supplemental else lap>=3 and j%4==lap%4)
        alternate=1+j%3 if supplemental else 0
        view=rare[lap%len(rare)] if use_rare else views[(lap+alternate)%len(views)]
        public = view["public"]
        slots=SUPPLEMENT_SLOTS if supplemental else ROLE_SLOTS
        kind=slots[(j+3*lap)%len(slots)]
        tier = {"boss":"Boss","elite":"Elite","ordinary":"ordinary"}.get(kind)
        if tier is None:
            tier = ("ordinary","Elite","Boss")[key(i,seed)%3]
        enemies = ranked(region_pool(public,tier),role,seed,lap,tier)
        enc = enemies[(lap+j)%len(enemies)]
        hp = public["max"] if kind!="low" else max(1,min(public["hp"],int(public["max"]*.34)))
        ident = f"{role}/{i:08d}"
        out.append(task(seed,tape[:view["step"]],public,enc,hp,role,ident,key(role,i,seed,enc,hp),
                        unit=ident,view=0,kind=kind,condition=0,fold=0,rare=bool(use_rare)))
    return out


def pilot_items(count):
    pool = world_pool(count)
    return make_training(pool,0,count,"pilot")


def freeze_stream(lanes):
    from math import floor
    pilot = read(OUT / "battle-pilot.json")
    assert pilot["counts"].get("engine_error",0)==0 and pilot["counts"]["verified"]>=pilot["planned"]*.97
    assert all((OUT/f"battle-plan-{role}.json.gz").exists() for role in ("dev","confirm","marginal"))
    checked = read(OUT / "reuse-ov2.json")
    assert checked["n"] == 8192
    speed = pilot["counts"]["verified"]/pilot["wall_s"]
    probe = read(OUT / "training-probe.json")["phases"]
    safe_rate = max(probe["matched"]["steps_per_s"], probe["progress"]["steps_per_s"]*.75)*.70
    reserve = max(75*60, 32768/safe_rate+30*60)
    stops = min(deadline("data_latest"),deadline("hard")-reserve)
    allocation = dict(hard_deadline=read(OUT/"clock.json")["hard"],
                      data_stop=datetime.fromtimestamp(stops).astimezone().isoformat(),
                      training_reserve_reason="Measured hardware reserve for fixed inventory training, confirmation and archive",
                      reserve_seconds=deadline("hard")-stops, gpu_probe=probe,
                      source_reuse=sha(OUT/"reuse-ov2.json"), pilot=sha(OUT/"battle-pilot.json"),
                      heldout={role:sha(OUT/f"battle-plan-{role}.json.gz") for role in ("dev","confirm","marginal")},
                      verified_pilot_per_s=speed, slots=ROLE_SLOTS, lanes=lanes,
                      quota_basis="ordinary labels dominate reuse; make Elite, Boss and sub-40%-HP queries most of the expansion",
                      batch=max(128,min(640,floor(speed*110/32)*32)), model_ceiling=None,
                      source_order="persisted hash ordering; first distinct stage per source, then additional snapshots and encounter variants",
                      missing_coverage_rule="from lap four, rotate a quarter of qualifying source views through self-damage, exhaust, multi-hit strength and energy/draw combinations")
    save(OUT / "production-freeze.json", allocation)
    return allocation


def freeze_supplement(lanes):
    from time import sleep
    from pathlib import Path
    from guard import win
    before=win.cpu_times()
    sleep(2)
    after=win.cpu_times()
    busy=1-(after[0]-before[0])/(after[1]-before[1])
    resources=win.resources(Path.cwd(),gpu=True)
    parent=read(OUT/"production-freeze.json")
    freeze=dict(lanes=lanes, data_stop=parent["data_stop"], batch=224, verified_pilot_per_s=parent["verified_pilot_per_s"]*.45,
                source_reuse=parent["source_reuse"], base_production=sha(OUT/"production-freeze.json"),
                dedicated_heldout_jobs_drained=True,cpu_active_fraction=busy,system=resources,
                slots=SUPPLEMENT_SLOTS,emphasis="under-40%-HP, same-difficulty alternatives, naturally qualifying combinations",
                plan_space="role=supplement, separate keys and evidence; primary batches untouched")
    save(OUT/"supplement-freeze.json",freeze)
    return freeze


def stream(lanes,supplemental=False):
    from bs_collect import init_lab, produce_batch
    role="supplement" if supplemental else "train"
    ledger=OUT/("supplement-progress.json" if supplemental else "production-progress.json")
    p=OUT/("supplement-freeze.json" if supplemental else "production-freeze.json")
    frozen=read(p) if p.exists() else (freeze_supplement(lanes) if supplemental else freeze_stream(lanes))
    assert frozen["lanes"]==lanes and sha(OUT/"reuse-ov2.json")==frozen["source_reuse"]
    pool = world_pool()
    if supplemental:
        pool.sort(key=lambda x:key("supplement-source-order",x[0]))
    print("loaded frozen natural sources",len(pool),flush=True)
    manifests=RAW/("supplement-plans" if supplemental else "batch-plans")
    receipts=RAW/("supplement-receipts" if supplemental else "batch-receipts")
    completed = read(ledger)["batches"] if ledger.exists() else []
    step = sum(b["planned"] for b in completed)
    totals = Counter()
    for item in completed:
        totals.update(item["counts"])
    begin = perf_counter()
    cutoff = datetime.fromisoformat(frozen["data_stop"]).timestamp()
    with ProcessPoolExecutor(max_workers=lanes,initializer=init_lab) as workers:
        while time()<cutoff and shutil.disk_usage(RAW).free > 8*2**30:
            batch = len(completed)+1
            plan = manifests/f"{batch:05d}.json.gz"
            remaining = cutoff-time()
            count = min(frozen["batch"],max(1,int(remaining*frozen["verified_pilot_per_s"]*.8)))
            work = read(plan) if plan.exists() else make_training(pool,step,count,role)
            if not plan.exists():
                save(plan, work)
            result = produce_batch(workers,batch,work,cutoff)
            result.update(plan=sha(plan), plan_path=plan.relative_to(RAW).as_posix())
            completed.append(result)
            step += len(work)
            totals.update(result["counts"])
            save(receipts/f"{batch:05d}.json",result)
            failed = result["counts"].get("engine_error",0)>=3
            save(ledger,dict(batches=completed,counts=totals,planned=step,wall_s=perf_counter()-begin,
                             stop="systemic_native_error" if failed else "running",freeze=sha(p)))
            print(batch,dict(result["counts"]),dict(totals),round(result["wall_s"],2),flush=True)
            if failed:
                save(OUT/("supplement-failure.json" if supplemental else "production-failure.json"),result)
                raise RuntimeError("Systemic native verification failure; retained all completed receipts")
    save(ledger,dict(batches=completed,counts=totals,planned=step,wall_s=perf_counter()-begin,
                     stop="time_line" if time()>=cutoff else "disk_reserve",freeze=sha(p)))


if __name__ == "__main__":
    import sys
    action = sys.argv[1]
    if action == "panels":
        for role in ("dev","confirm","marginal"):
            items = panel_items(role)
            assert items or role == "marginal"
            save(OUT/f"battle-plan-{role}.json.gz",items)
            print(role,len(items),len({i["seed"] for i in items}),dict(Counter(i["kind"] for i in items)),flush=True)
    elif action == "freeze":
        freeze_stream(int(sys.argv[2]))
    elif action == "complete-marginal-menu":
        current = OUT/"battle-plan-marginal.json.gz"
        prior = OUT/"battle-plan-marginal-initial.json.gz"
        assert not (OUT/"production-freeze.json").exists() and not (OUT/"battle-marginal.json").exists()
        assert not prior.exists()
        fixed = marginal_items()
        assert [r for r in fixed if r["kind"]!="marginal_relic"] == read(current)
        shutil.copyfile(current,prior)
        save(current,fixed)
        save(OUT/"marginal-menu-audit.json",dict(basis=sha(prior),plan=sha(current),
             relic=sum(r["kind"]=="marginal_relic" for r in fixed),native_surface="PickRelicReward / SkipRelic",
             finalized_before_formal_production=True))
        print("marginal legal menu plan complete",len(fixed),dict(Counter(r["kind"] for r in fixed)),flush=True)
    elif action == "relic":
        assert not (OUT/"model-sealed.json").exists()
        extra=marginal_items(True)
        assert extra
        stored=OUT/"battle-plan-relic.json.gz"
        save(stored,extra)
        save(OUT/"relic-screen-lock.json",dict(source=sha(OUT/"fresh-world-plan.json"),plan=sha(stored),cases=len(extra)//16,
            rule="first legal TakeReward/SkipReward for the same publicly visible relic index on the frozen relic subcohort"))
        print("relic comparisons locked",len(extra)//16,flush=True)
