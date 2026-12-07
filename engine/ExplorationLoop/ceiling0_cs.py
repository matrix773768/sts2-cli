"""Check the already validated CombatSolver native harness on opened engineering roots."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
from shutil import copyfile
import subprocess
from time import perf_counter

from ceiling0_paths import OUT, RAW, REPO, read, save, pin

SIBLING=REPO.parent/"sts2-cli"
BUILD=SIBLING/"logs/hk1a-final-build/build.json"
PANEL=SIBLING/"logs/m1-dc3a-frozen/pilot.json"
CLR=SIBLING/"logs/m0-v5/dotnet9/dotnet.exe"
ROOTS={"HAUNTED_SHIP_NORMAL":10000,"BYGONE_EFFIGY_ELITE":10000,"THE_KIN_BOSS":10000,"KAISER_CRAB_BOSS":30000}
GAME_1131="62ecbe91093e1fa862de4329aac865209dcb297804caf0f0520d92d8c0b4a9c3"


def invoke(mode,build,folder,budget):
    out=folder/(mode+".json")
    argv=[str(p) for p in (CLR,"exec","--runtimeconfig",build["runtime_copy"],build["dll"],"--hk1a",mode,
                           folder/"root.json",out,budget,folder/"route.json")]
    log=folder/(mode+".log")
    t=perf_counter()
    with log.open("wb") as stream:
        try:
            proc=subprocess.run(argv,cwd=build["tree"],env=dict(os.environ,DOTNET_PROCESSOR_COUNT="1"),stdout=stream,
                                stderr=subprocess.STDOUT,timeout=75+budget/1000,creationflags=subprocess.CREATE_NO_WINDOW)
            code=proc.returncode
        except subprocess.TimeoutExpired:
            code=124
    return (read(out) if code==0 and out.is_file() else None),dict(wall=perf_counter()-t,code=code,log=pin(log),
            output=pin(out) if out.is_file() else None)


def control(case,build,root):
    encounter=case["spec"]["encounter"]
    budget=ROOTS[encounter]
    folder=root/encounter
    save(folder/"root.json",dict(spec=case["spec"]))
    row=dict(encounter=encounter,budget_ms=budget,root_id=case["id"],root=pin(folder/"root.json"),
             information="offline_oracle_full_rng",pair_5c=False,ascension=case["spec"]["ascension"])
    search,row["solve"]=invoke("solve",build,folder,budget)
    if search is None:
        row["status"]="timeout" if row["solve"]["code"]==124 else "interface_error"
    elif search["route"] is None:
        row.update(status="no_win_within_budget",boundary=search["boundary"],search_s=search["WallSeconds"])
    else:
        save(folder/"route.json",search["route"])
        replay,row["replay"]=invoke("replay",build,folder,budget)
        row.update(status="win_not_verified",boundary=search["boundary"],search_s=search["WallSeconds"],
                   actions=len(search["route"]["Actions"]),route=pin(folder/"route.json"))
        if replay is not None and replay["identity"]==search["identity"] and replay["status"]=="native_win":
            row.update(status="verified_native_win",entry_hp=replay["initial"]["Hp"],locked_hp=replay["lockedHp"],
                       post_hp=replay["hp"],potions_used=0,replay_ms=replay["replayMs"],prediction=replay["prediction"],
                       turn_mismatches=len(replay["diagnostics"]))
    save(folder/"receipt.json",row)
    return row


def prepare():
    from hashlib import sha256
    build=read(BUILD)
    dll=Path(build["dll"])
    executable=sha256(dll.read_bytes()).hexdigest()
    assert executable==build["artifacts"][str(dll)]
    original=read(dll.with_suffix(".runtimeconfig.json"))
    config=original["runtimeOptions"]["configProperties"]
    old_game=Path(config["Sts2DataDir"])
    dest=RAW/"cs-runtime"
    dest.mkdir(parents=True,exist_ok=True)
    managed=SIBLING/"lib/sts2.dll"
    assert sha256(managed.read_bytes()).hexdigest()==GAME_1131
    copyfile(managed,dest/"sts2.dll")
    for name,h in build["artifacts"].items():
        src=Path(name)
        if src.resolve().parent!=old_game.resolve() or src.suffix.lower()!=".dll" or src.name=="sts2.dll":
            continue
        local=SIBLING/"lib"/src.name
        for candidate in (local,src):
            if candidate.is_file() and sha256(candidate.read_bytes()).hexdigest()==h:
                copyfile(candidate,dest/candidate.name)
                break
    config["Sts2DataDir"]=str(dest.resolve())
    build["runtime_copy"]=dest/"OfflineSearchHarness.runtimeconfig.json"
    save(build["runtime_copy"],original)
    return build,executable


def run():
    build,executable=prepare()
    cases=[c for c in read(PANEL)["worlds"] if c["spec"]["encounter"] in ROOTS]
    assert len(cases)==len(ROOTS)
    from time import time_ns
    root=RAW/"cs"/str(time_ns())
    root.mkdir(parents=True)
    for case in cases:
        (root/case["spec"]["encounter"]).mkdir()
    p=root/"control-plan.json"
    save(p,dict(panel="already opened DC3A HotKernel engineering pilot",roots=cases,budget_ms=ROOTS))
    t=perf_counter()
    with ThreadPoolExecutor(4) as pool:
        result=list(pool.map(lambda case:control(case,build,root),cases))
    save(OUT/"cs.json",dict(scope="nonmatching native game control",target_pairs=0,version=build["version"],dll_sha256=executable,
         game_sha256=GAME_1131,runtime=pin(build["runtime_copy"]),plan=pin(p),elapsed=perf_counter()-t,records=result))
    print("CS native engineering controls",[(r["encounter"],r["status"]) for r in result],flush=True)


if __name__=="__main__":
    run()
